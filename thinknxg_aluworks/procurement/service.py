"""Database-backed procurement: builds a requirement from the approved estimate, checks stock, reserves, requests."""

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import flt, getdate, now_datetime, today

from thinknxg_aluworks.estimation import costing
from thinknxg_aluworks.estimation import service as estimation
from thinknxg_aluworks.procurement import rules

ACTIVE = ("Draft", "Planned")


def settings():
	return frappe.get_cached_doc("NXG Aluworks Settings")


def sales_order_facts(sales_order):
	so = frappe.db.get_value(
		"Sales Order", sales_order,
		["name", "company", "docstatus", "delivery_date", "customer_name", "nxg_quotation", "nxg_enquiry"], as_dict=True,
	)
	if not so:
		frappe.throw(_("Sales Order {0} was not found").format(sales_order))
	if so.docstatus == 2:
		frappe.throw(_("Sales Order {0} is cancelled").format(sales_order))
	if not so.nxg_quotation:
		frappe.throw(_("Sales Order {0} was not made from an Aluworks quotation, so it has no openings to plan").format(sales_order))
	return so


def item_info(per_opening):
	"""The thinkNXG ERP Items behind the profiles, hardware, glass and accessories used, with their stock units."""
	refs = {"profile": set(), "hardware": set(), "glass_specification": set(), "item": set()}
	for o in per_opening:
		for l in o["lines"]:
			for k in refs:
				if l.get(k):
					refs[k].add(l[k])
	ref_item, profiles = {}, {}
	for r in frappe.get_all("NXG Profile Master", filters={"name": ["in", list(refs["profile"]) or [""]]}, fields=["name", "item", "standard_length_mm", "weight_per_metre_kg"]):
		ref_item[("Profile", r.name)] = r.item
		profiles[r.name] = {"bar_mm": r.standard_length_mm, "weight": r.weight_per_metre_kg}
	for r in frappe.get_all("NXG Hardware Master", filters={"name": ["in", list(refs["hardware"]) or [""]]}, fields=["name", "item"]):
		ref_item[("Hardware", r.name)] = r.item
	for r in frappe.get_all("NXG Glass Specification", filters={"name": ["in", list(refs["glass_specification"]) or [""]]}, fields=["name", "item"]):
		ref_item[("Glass", r.name)] = r.item
	codes = {v for v in ref_item.values() if v} | refs["item"]
	items = {
		r.name: {"uom": r.stock_uom, "item_name": r.item_name, "disabled": r.disabled}
		for r in frappe.get_all("Item", filters={"name": ["in", list(codes) or [""]]}, fields=["name", "item_name", "stock_uom", "disabled"])
	}
	return {"ref_item": ref_item, "items": items, "profiles": profiles}


def build(sales_order):
	"""Rebuild the opening-wise bill of materials of the order's approved estimate. Returns the values of a new requirement."""
	so = sales_order_facts(sales_order)
	q = frappe.get_doc("NXG Quotation", so.nxg_quotation)
	est = frappe.db.get_value("NXG Estimate", q.estimate, ["name", "cost_sheet", "conversion_rate"], as_dict=True)
	data = estimation.load_inputs(q.enquiry)
	by_open = {o["name"]: o for o in data["openings"]}
	sheet = frappe.get_doc("NXG Cost Sheet", est.cost_sheet).as_dict()
	rates = costing.index_rates(sheet, flt(est.conversion_rate))
	per_opening, warnings = [], []
	for row in q.items:
		o = by_open.get(row.project_opening)
		if not row.configuration:
			warnings.append(_("Opening {0} has no approved configuration, so it has no materials").format(row.opening_ref))
			continue
		if not o or o["configuration"] != row.configuration:
			frappe.throw(_("The approved configuration of opening {0} changed after the quotation. Re-estimate and re-quote before planning materials.").format(row.opening_ref))
		cfg = data["configs"][o["configuration"]]
		lines, _w = costing.opening_materials(cfg["components"], cfg, data["catalog"], rates, flt(cfg["profile_wastage"]))
		per_opening.append({"project_opening": row.project_opening, "opening_ref": row.opening_ref, "location": row.location, "quantity": row.quantity, "lines": lines})
	stored = frappe.db.get_all("NXG Estimate Material", filters={"parent": q.estimate, "parenttype": "NXG Estimate"}, fields=["material_kind", "description", "quantity"])
	diffs = rules.estimate_differences(costing.aggregate_bom([(p["quantity"], p["lines"]) for p in per_opening]), stored)
	if diffs:
		frappe.throw(_("The materials no longer match the approved estimate {0}: {1}. Re-estimate and re-quote before planning materials.").format(q.estimate, "; ".join(diffs[:5])))
	lines = rules.build_lines(per_opening, item_info(per_opening))
	for l in lines:
		if l["status"] in ("No Item", "Problem"):
			warnings.append(f"{l['opening_ref']} {l['description']}: {l['note']}")
	cfg = settings()
	return {
		"sales_order": so.name, "nxg_quotation": q.name, "enquiry": q.enquiry, "estimate": q.estimate, "company": so.company,
		"customer_name": so.customer_name, "project_name": q.project_name,
		"warehouse": cfg.get("default_source_warehouse"),
		"required_by": rules.required_by(getdate(so.delivery_date) if so.delivery_date else None, cfg.get("procurement_lead_days") or 14, getdate(today())),
		"warnings": "\n".join(dict.fromkeys(warnings)), "lines": lines,
	}


# ---------------------------------------------------------------- stock
def warehouses(warehouse):
	if not warehouse:
		return []
	from erpnext.stock.doctype.warehouse.warehouse import get_child_warehouses

	return get_child_warehouses(warehouse)


def on_hand(items, warehouse):
	"""{item: (actual quantity, quantity on open purchase orders)} over the warehouse and its children."""
	tree = warehouses(warehouse)
	if not items or not tree:
		return {}
	b = frappe.qb.DocType("Bin")
	rows = frappe.qb.from_(b).select(b.item_code, b.actual_qty, b.ordered_qty).where(b.item_code.isin(list(items))).where(b.warehouse.isin(tree)).run(as_dict=True)
	out = {}
	for r in rows:
		a, o = out.get(r.item_code, (0.0, 0.0))
		out[r.item_code] = (a + flt(r.actual_qty), o + flt(r.ordered_qty))
	return out


def reserved(items, warehouse, exclude_requirement=None):
	"""{item: quantity held by active reservations}, optionally leaving out one requirement's own."""
	tree = warehouses(warehouse)
	if not items or not tree:
		return {}
	t = frappe.qb.DocType("NXG Stock Reservation")
	q = frappe.qb.from_(t).select(t.item, Sum(t.quantity).as_("qty")).where(t.status == "Active").where(t.item.isin(list(items))).where(t.warehouse.isin(tree)).groupby(t.item)
	if exclude_requirement:
		q = q.where(t.requirement != exclude_requirement)
	return {r.item: flt(r.qty) for r in q.run(as_dict=True)}


def fill_items(doc):
	"""Recompute the item rows from the lines and the stock position. Keeps what was already requested."""
	old = {r.item: r for r in doc.get("items") or []}
	summary = rules.summarize([l.as_dict() for l in doc.lines])
	codes = [s["item"] for s in summary]
	stock = on_hand(codes, doc.warehouse) if doc.warehouse else {}
	held_other = reserved(codes, doc.warehouse, doc.name) if doc.warehouse else {}
	mine = {}
	for l in doc.lines:
		if l.status == "Stock" and l.item:
			mine[l.item] = mine.get(l.item, 0.0) + flt(l.reserved_qty)
	names = {r.name: r.item_name for r in frappe.get_all("Item", filters={"name": ["in", codes or [""]]}, fields=["name", "item_name"])}
	doc.set("items", [])
	for s in summary:
		prev = old.get(s["item"])
		actual, incoming = stock.get(s["item"], (0.0, 0.0))
		requested = flt(prev.requested_qty) if prev else 0.0
		pos = rules.item_position(s.get("raw_qty", s["required_qty"]), mine.get(s["item"], 0.0), requested, s["uom"])
		doc.append("items", {
			"item": s["item"], "item_name": names.get(s["item"]), "uom": s["uom"], "required_qty": s["required_qty"], "on_hand_qty": round(actual, 3),
			"other_reserved_qty": round(held_other.get(s["item"], 0.0), 3), "incoming_qty": round(incoming, 3),
			"reserved_qty": round(mine.get(s["item"], 0.0), 3), "shortage_qty": pos["shortage_qty"], "requested_qty": requested,
			"material_request": prev.material_request if prev else None,
		})
	doc.short_items = sum(1 for r in doc.items if flt(r.shortage_qty) > 0)
	doc.fully_covered = 1 if doc.items and not doc.short_items else 0


def plan(doc):
	"""Reserve what is free, line by line (top-up only), and refresh the shortage."""
	frappe.db.get_value("NXG Material Requirement", doc.name, "name", for_update=True)  # row lock: two planners cannot reserve the same stock at once
	ok = [l for l in doc.lines if l.status == "Stock" and l.item]
	codes = sorted({l.item for l in ok})
	stock = on_hand(codes, doc.warehouse)
	held = reserved(codes, doc.warehouse)
	free = {c: stock.get(c, (0.0, 0.0))[0] - held.get(c, 0.0) for c in codes}
	new = rules.allocate([{"id": l.name, "item": l.item, "quantity": l.quantity, "reserved": l.reserved_qty} for l in ok], free)
	for l in ok:
		target = new[l.name]
		if target - flt(l.reserved_qty) > rules.EPS:
			save_reservation(doc, l, target)
			l.reserved_qty = target
	fill_items(doc)
	doc.status, doc.planned_on = "Planned", now_datetime()


def save_reservation(doc, line, quantity):
	name = frappe.db.get_value("NXG Stock Reservation", {"requirement": doc.name, "requirement_line": line.name, "status": "Active"})
	if name:
		frappe.db.set_value("NXG Stock Reservation", name, "quantity", quantity)
		return
	frappe.get_doc({
		"doctype": "NXG Stock Reservation", "title": f"{line.item} / {line.opening_ref}", "requirement": doc.name, "requirement_line": line.name, "sales_order": doc.sales_order,
		"project_opening": line.project_opening, "opening_ref": line.opening_ref, "item": line.item, "uom": line.uom, "quantity": quantity,
		"warehouse": doc.warehouse, "status": "Active",
	}).insert(ignore_permissions=True)


def release(requirement):
	for name in frappe.get_all("NXG Stock Reservation", filters={"requirement": requirement, "status": "Active"}, pluck="name"):
		frappe.db.set_value("NXG Stock Reservation", name, "status", "Released")


def request_materials(doc):
	"""One draft Material Request for the shortage not yet requested. Returns its name, or None when nothing is short."""
	from thinknxg_aluworks.boq import service as boq_service

	boq_service.assert_not_in_boq(doc.name)
	todo = []
	for r in doc.items:
		to_request = max(flt(r.shortage_qty) - flt(r.requested_qty), 0.0)
		if to_request > 0:
			todo.append((r, to_request))
	if not todo:
		return None
	mr = frappe.get_doc({
		"doctype": "Material Request", "material_request_type": "Purchase", "company": doc.company, "transaction_date": today(),
		"schedule_date": doc.required_by, "nxg_requirement": doc.name,
		"items": [
			{"item_code": r.item, "qty": qty, "uom": r.uom, "stock_uom": r.uom, "conversion_factor": 1, "warehouse": doc.warehouse,
			 "schedule_date": doc.required_by, "sales_order": doc.sales_order}
			for r, qty in todo
		],
	})
	mr.flags.ignore_permissions = True
	mr.insert()
	for r, qty in todo:
		r.requested_qty = flt(r.requested_qty) + qty
		r.material_request = mr.name
	return mr.name


def refresh_planned():
	"""Daily: stock may have arrived. Top up the reservations of planned requirements and refresh their shortage."""
	count = 0
	for name in frappe.get_all("NXG Material Requirement", filters={"status": "Planned"}, pluck="name"):
		doc = frappe.get_doc("NXG Material Requirement", name)
		if frappe.db.get_value("Sales Order", doc.sales_order, "docstatus") != 1:
			continue
		plan(doc)
		doc.flags.ignore_permissions = True
		doc.save()
		count += 1
	return count


def sales_order_cancelled(doc, method=None):
	"""doc_events hook: a cancelled Sales Order frees its reservations and closes its requirement."""
	for name in frappe.get_all("NXG Material Requirement", filters={"sales_order": doc.name, "status": ["in", list(ACTIVE)]}, pluck="name"):
		release(name)
		frappe.db.set_value("NXG Material Requirement", name, "status", "Cancelled")
