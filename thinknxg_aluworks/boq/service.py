"""Database-backed BOQ: fetches the shortage of Material Requirements, takes manual items, prices rows and reviews a re-fetch."""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from thinknxg_aluworks.boq import rules
from thinknxg_aluworks.procurement import rules as procurement_rules


def active_boqs(requirement, exclude=None):
	"""Names of the open BOQs that already hold this Material Requirement."""
	rows = frappe.get_all("NXG BOQ Source", filters={"requirement": requirement, "parenttype": "NXG Project BOQ"}, pluck="parent")
	states = list(rules.OPEN_STATES)
	return [b for b in dict.fromkeys(rows) if b != exclude and frappe.db.get_value("NXG Project BOQ", b, "status") in states]


def assert_not_in_boq(requirement):
	"""A requirement a BOQ imported is requested through that BOQ only."""
	boqs = active_boqs(requirement)
	if boqs:
		frappe.throw(_("{0} is part of {1}. Raise its Material Requests from that BOQ.").format(requirement, ", ".join(boqs)))


def ensure_project(sales_order):
	"""The thinkNXG ERP Project of a Sales Order; created from the order when it has none."""
	project = frappe.db.get_value("Sales Order", sales_order, "project")
	if project and frappe.db.exists("Project", project):
		return project
	so = frappe.db.get_value("Sales Order", sales_order, ["company", "customer", "delivery_date", "transaction_date", "name"], as_dict=True)
	title = frappe.db.get_value("NXG Material Requirement", {"sales_order": sales_order}, "project_name") or sales_order
	doc = frappe.get_doc({
		"doctype": "Project", "project_name": f"{title} ({sales_order})"[:140], "company": so.company, "customer": so.customer,
		"sales_order": sales_order, "expected_start_date": so.transaction_date, "expected_end_date": so.delivery_date, "status": "Open",
	})
	doc.flags.ignore_permissions = True
	doc.insert()
	frappe.db.set_value("Sales Order", sales_order, "project", doc.name, update_modified=False)
	return doc.name


def requirement_rows(requirement):
	"""{(requirement, row name): fetchable} for one Material Requirement, with the row itself."""
	req = frappe.get_doc("NXG Material Requirement", requirement)
	out = {}
	for r in req.items:
		qty = rules.fetchable(r.shortage_qty, r.requested_qty)
		out[(req.name, r.name)] = {"qty": qty, "row": r, "warehouse": req.warehouse, "required_by": req.required_by}
	return req, out


def candidates(sales_order, boq=None):
	"""Material Requirements of the order that can be fetched now, with how many items still need buying."""
	result = []
	for name in frappe.get_all("NXG Material Requirement", filters={"sales_order": sales_order, "status": ["in", ["Planned", "Closed"]]}, pluck="name"):
		_req, rows = requirement_rows(name)
		todo = sum(1 for v in rows.values() if v["qty"] > rules.EPS)
		clash = active_boqs(name, exclude=boq)
		result.append({"name": name, "items": todo, "imported_in": ", ".join(clash)})
	return result


def rate_for(item, company, currency=None):
	"""(rate, source): last purchase rate, valuation rate, standard buying Item Price, then the Cost Sheet rate of an accessory item."""
	found = {}
	data = frappe.db.get_value("Item", item, ["last_purchase_rate", "valuation_rate"], as_dict=True) or {}
	found["Last Purchase Rate"] = flt(data.get("last_purchase_rate"))
	found["Valuation Rate"] = flt(data.get("valuation_rate"))
	price = frappe.db.get_value("Item Price", {"item_code": item, "buying": 1, **({"currency": currency} if currency else {})}, "price_list_rate", order_by="valid_from desc, modified desc")
	found["Item Price"] = flt(price)
	sheet_currency = {"currency": currency} if currency else {}
	sheets = frappe.get_all("NXG Cost Sheet", filters={"company": company, "docstatus": 1, **sheet_currency}, pluck="name", order_by="valid_from desc, modified desc", limit=3)
	for sheet in sheets:
		rate = frappe.db.get_value("NXG Cost Sheet Rate", {"parent": sheet, "parenttype": "NXG Cost Sheet", "rate_for": "Accessory", "item": item}, "rate")
		if flt(rate) > 0:
			found["Cost Sheet"] = flt(rate)
			break
	return rules.pick_rate(found)


def _find_row(doc, item, warehouse):
	for row in doc.items:
		if row.item_code == item and (row.warehouse or "") == (warehouse or ""):
			return row
	return None


def _add_source(doc, requirement, row_name, row, qty, warehouse):
	doc.append("sources", {
		"item_code": row.item, "warehouse": warehouse, "requirement": requirement, "requirement_item": row_name, "required_qty": row.required_qty,
		"shortage_qty": row.shortage_qty, "requested_qty": row.requested_qty, "fetched_qty": qty, "fetched_on": now_datetime(),
	})


def fetch_requirements(doc, names):
	"""Add the shortage of the chosen requirements. Items with nothing left to request are skipped; the rest consolidate by item and warehouse."""
	if doc.status not in rules.EDITABLE:
		frappe.throw(_("A BOQ can only be changed while it is Draft or Pending Review"))
	added = skipped = 0
	for name in names:
		req = frappe.db.get_value("NXG Material Requirement", name, ["sales_order", "status"], as_dict=True)
		if not req or req.sales_order != doc.sales_order:
			frappe.throw(_("{0} does not belong to Sales Order {1}").format(name, doc.sales_order))
		if req.status not in ("Planned", "Closed"):
			frappe.throw(_("Plan {0} first: its shortage is only known once stock has been checked").format(name))
		clash = active_boqs(name, exclude=doc.name)
		if clash:
			frappe.throw(_("{0} is already in {1}").format(name, ", ".join(clash)))
		already = {s.requirement_item for s in doc.sources if s.requirement == name}
		requirement, rows = requirement_rows(name)
		for (_n, row_name), info in rows.items():
			if row_name in already:
				continue
			if info["qty"] <= rules.EPS:
				skipped += 1
				continue
			row = info["row"]
			target = _find_row(doc, row.item, info["warehouse"])
			if not target:
				target = doc.append("items", {
					"item_code": row.item, "item_name": row.item_name, "uom": row.uom, "warehouse": info["warehouse"], "required_date": info["required_by"],
					"required_qty": 0, "available_stock": 0, "allocated_qty": 0, "shortage_qty": 0, "additional_qty": 0,
				})
			target.required_qty = flt(target.required_qty) + flt(row.required_qty)
			target.available_stock = flt(target.available_stock) + flt(row.on_hand_qty)
			target.allocated_qty = flt(target.allocated_qty) + flt(row.reserved_qty)
			target.shortage_qty = flt(target.shortage_qty) + info["qty"]
			_add_source(doc, name, row_name, row, info["qty"], info["warehouse"])
			added += 1
	return {"added": added, "skipped": skipped}


def refresh_preview(doc):
	"""What a re-fetch would change, per source row, plus items newly short on an imported requirement. Nothing is saved."""
	sources = {(s.requirement, s.requirement_item): flt(s.fetched_qty) for s in doc.sources}
	latest = {}
	meta = {}
	for name in dict.fromkeys(s.requirement for s in doc.sources):
		_req, rows = requirement_rows(name)
		for key, info in rows.items():
			latest[key] = info["qty"]
			meta[key] = info["row"]
	out = []
	for d in rules.refresh_diff(sources, latest):
		req, row_name = d["key"]
		row = meta.get(d["key"])
		item = row.item if row else next((s.item_code for s in doc.sources if (s.requirement, s.requirement_item) == d["key"]), "")
		out.append({"requirement": req, "requirement_item": row_name, "item_code": item, "status": d["status"], "old": d["old"], "new": d["new"]})
	return out


def apply_refresh(doc, keys):
	"""Apply the chosen differences. Manual rows and additional quantities are never touched; a row left with no quantity is removed only when it had no manual part."""
	if doc.status not in rules.EDITABLE:
		frappe.throw(_("A BOQ can only be changed while it is Draft or Pending Review"))
	wanted = {(k["requirement"], k["requirement_item"]) for k in keys}
	changed = 0
	for d in refresh_preview(doc):
		key = (d["requirement"], d["requirement_item"])
		if key not in wanted:
			continue
		requirement, rows = requirement_rows(d["requirement"])
		info = rows.get(key)
		src = next((s for s in doc.sources if (s.requirement, s.requirement_item) == key), None)
		if d["status"] == "new":
			fetch_requirements(doc, [d["requirement"]])
			changed += 1
			continue
		row = _find_row(doc, src.item_code, src.warehouse)
		new = d["new"]
		if row:
			row.shortage_qty = max(flt(row.shortage_qty) - flt(src.fetched_qty) + new, 0)
			if info:
				src.required_qty = info["row"].required_qty
				src.shortage_qty = info["row"].shortage_qty
				src.requested_qty = info["row"].requested_qty
		src.fetched_qty = new
		src.fetched_on = now_datetime()
		if new <= rules.EPS:
			doc.remove(src)
			if row and flt(row.shortage_qty) <= rules.EPS and flt(row.additional_qty) <= rules.EPS:
				doc.remove(row)
		changed += 1
	return changed


def fill_row(doc, row):
	if not row.item_code:
		return
	data = frappe.db.get_value("Item", row.item_code, ["item_name", "stock_uom", "description"], as_dict=True) or {}
	row.item_name = data.get("item_name") or row.item_name
	row.uom = row.uom or data.get("stock_uom")
	if not row.description:
		row.description = (data.get("description") or "")[:500]


def recalculate(doc, before=None):
	"""Quantities, source type, rates and totals. Reads the shortage; never recomputes it."""
	before = before or {}
	by_row = {}
	for s in doc.sources:
		if flt(s.fetched_qty) > 0:
			by_row[(s.item_code, s.warehouse or "")] = True
	for row in doc.items:
		fill_row(doc, row)
		whole_uom = procurement_rules.is_whole_uom(row.uom)
		row.additional_qty = rules.whole(row.additional_qty, whole_uom)
		row.boq_qty = rules.row_qty(row.shortage_qty, row.additional_qty)
		row.source_type = rules.source_type(row.shortage_qty, row.additional_qty, (row.item_code, row.warehouse or "") in by_row)
		old = before.get(row.name) or {}
		looked = (0.0, "")
		if flt(row.rate) <= 0:
			looked = rate_for(row.item_code, doc.company, doc.currency)
		row.rate, row.rate_source = rules.row_rate(row.rate, row.rate_source, old.get("rate"), old.get("rate_source"), looked)
		row.amount = rules.row_amount(row.boq_qty, row.rate)
		row.pending_qty = max(flt(row.boq_qty) - flt(row.requested_qty), 0)
	for k, v in rules.totals([r.as_dict() for r in doc.items]).items():
		doc.set(k, v)
