"""Database-backed cutting: builds the plan of a production order, saves it, releases it and keeps the offcut register."""

import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

from thinknxg_aluworks.cutting import rules
from thinknxg_aluworks.procurement.service import sales_order_facts

COMPONENT_FIELDS = ["parent", "component_kind", "profile", "element", "description", "qty", "length_mm", "width_mm", "height_mm", "cut_angle"]


def settings():
	return frappe.get_cached_doc("NXG Aluworks Settings")


def opening_inputs(sales_order):
	"""The openings of the order's quotation with the components of their approved configurations. Returns (order facts, openings, warnings)."""
	so = sales_order_facts(sales_order)
	q = frappe.get_doc("NXG Quotation", so.nxg_quotation)
	names = [r.configuration for r in q.items if r.configuration]
	cfgs = {
		c.name: c
		for c in frappe.get_all(
			"NXG Product Configuration", filters={"name": ["in", names or [""]]}, fields=["name", "status", "colour_finish", "glass_specification"], limit_page_length=0
		)
	}
	comps = {}
	for c in frappe.get_all(
		"NXG Configuration Component", filters={"parent": ["in", names or [""]], "parenttype": "NXG Product Configuration"},
		fields=COMPONENT_FIELDS, order_by="parent asc, idx asc", limit_page_length=0,
	):
		comps.setdefault(c.pop("parent"), []).append(c)
	openings, warnings = [], []
	for row in q.items:
		if not row.configuration:
			warnings.append(_("Opening {0} has no approved configuration, so nothing is cut for it").format(row.opening_ref))
			continue
		cfg = cfgs.get(row.configuration)
		active = frappe.db.get_value("NXG Project Opening", row.project_opening, "active_configuration")
		if not cfg or cfg.status != "Approved" or active != row.configuration:
			frappe.throw(_("The approved configuration of opening {0} changed after the quotation. Re-estimate and re-quote before planning production.").format(row.opening_ref))
		openings.append({
			"project_opening": row.project_opening, "opening_ref": row.opening_ref, "location": row.location, "quantity": row.quantity,
			"configuration": row.configuration, "colour_finish": cfg.colour_finish, "glass_specification": cfg.glass_specification,
			"components": comps.get(row.configuration, []),
		})
	return so, openings, warnings


def profile_info(names):
	rows = frappe.get_all("NXG Profile Master", filters={"name": ["in", list(names) or [""]]}, fields=["name", "standard_length_mm", "item"], limit_page_length=0)
	return {r.name: {"bar_mm": r.standard_length_mm, "item": r.item} for r in rows}


def glass_sizes(specs, cfg):
	sizes = {}
	rows = frappe.get_all("NXG Glass Specification", filters={"name": ["in", list(specs) or [""]]}, fields=["name", "sheet_width_mm", "sheet_height_mm"], limit_page_length=0)
	for r in rows:
		w, h = flt(r.sheet_width_mm), flt(r.sheet_height_mm)
		if w <= 0 or h <= 0:
			w, h = flt(cfg.glass_sheet_width_mm), flt(cfg.glass_sheet_height_mm)
		sizes[r.name] = {"w": w, "h": h}
	return sizes


def available_offcuts(company, profiles):
	if not profiles:
		return []
	rows = frappe.get_all(
		"NXG Offcut", filters={"status": "Available", "profile": ["in", list(profiles)]},
		fields=["name", "profile", "colour_finish", "length_mm", "company"], order_by="length_mm asc", limit_page_length=0,
	)
	return [
		{"id": r.name, "profile": r.profile, "colour": r.colour_finish or "", "length": flt(r.length_mm)}
		for r in rows
		if not r.company or r.company == company
	]


def build_plan(sales_order):
	"""Work out the cutting of a Sales Order's openings. Nothing is saved."""
	so, openings, warnings = opening_inputs(sales_order)
	cfg = settings()
	try:
		bar_pieces, glass_pieces, more = rules.pieces_from_openings(openings)
	except ValueError as e:
		frappe.throw(str(e))
	warnings += more
	profiles = profile_info({p["profile"] for p in bar_pieces})
	offcuts = available_offcuts(so.company, profiles) if cint(cfg.use_offcuts) else []
	bars = rules.plan_bars(bar_pieces, profiles, flt(cfg.default_kerf_mm), flt(cfg.default_end_trim_mm), flt(cfg.reusable_offcut_min_mm), offcuts)
	sizes = glass_sizes({p["spec"] for p in glass_pieces}, cfg)
	glass = rules.plan_glass(glass_pieces, sizes, flt(cfg.glass_edge_trim_mm), flt(cfg.glass_cut_gap_mm), cint(cfg.glass_allow_rotation))
	warnings += bars["warnings"] + glass["warnings"]
	return {"company": so.company, "bars": bars, "glass": glass, "sizes": sizes, "warnings": warnings, "unplaced": len(bars["unplaced"]) + len(glass["unplaced"])}


def save_plan(order, built):
	"""Write the plan into the order's draft cutting plan (made if there is none). Returns the plan document."""
	plan = None
	if order.cutting_plan:
		status = frappe.db.get_value("NXG Cutting Plan", order.cutting_plan, "status")
		if status == "Released":
			frappe.throw(_("The cutting plan {0} is released. Reopen it before planning again.").format(order.cutting_plan))
		if status == "Draft":
			plan = frappe.get_doc("NXG Cutting Plan", order.cutting_plan)
	if not plan:
		plan = frappe.new_doc("NXG Cutting Plan")
		plan.production_order = order.name
	bars, glass = built["bars"], built["glass"]
	totals = rules.bar_totals(bars["summary"])
	plan.update({
		"title": f"{order.sales_order} cutting", "sales_order": order.sales_order, "company": built["company"], "status": "Draft", "generated_on": now_datetime(),
		"total_pieces": totals["pieces"], "new_bars": totals["new_bars"], "offcut_bars": totals["offcut_bars"], "waste_percent": totals["waste_percent"],
		"offcuts_created": sum(1 for b in bars["bars"] if b["remainder_kind"] == "Reusable Offcut"), "glass_sheets_count": len(glass["sheets"]),
		"glass_waste_percent": rules.glass_waste_percent(glass["sheets"], built["sizes"]), "unplaced_count": built["unplaced"],
		"warnings": "\n".join(dict.fromkeys(built["warnings"])), "glass_layout_html": rules.glass_svg(glass["sheets"]),
	})
	for table in ("summary", "bars", "pieces", "glass_sheets", "glass_pieces"):
		plan.set(table, [])
	for s in bars["summary"]:
		plan.append("summary", {
			"profile": s["profile"], "colour_finish": s["colour"] or None, "item": s["item"], "bar_length_mm": s["bar_mm"], "pieces": s["pieces"], "new_bars": s["new_bars"],
			"offcut_bars": s["offcut_bars"], "piece_length_m": s["piece_length_m"], "waste_percent": s["waste_percent"], "reusable_m": s["reusable_m"],
		})
	for b in bars["bars"]:
		plan.append("bars", {
			"bar_no": b["bar_no"], "profile": b["profile"], "colour_finish": b["colour"] or None, "source": b["source"], "offcut": b["offcut"],
			"stock_length_mm": b["stock_mm"], "cuts": rules.describe_cuts(b["pieces"]), "piece_count": len(b["pieces"]), "used_mm": b["used_mm"],
			"loss_mm": b["loss_mm"], "remainder_mm": b["remainder_mm"], "remainder_kind": b["remainder_kind"],
		})
		for seq, (p, pos) in enumerate(zip(b["pieces"], b["positions"]), 1):
			plan.append("pieces", {
				"bar_no": b["bar_no"], "sequence": seq, "profile": b["profile"], "colour_finish": b["colour"] or None, "opening_ref": p["opening_ref"],
				"element": p["element"], "length_mm": p["length"], "cut_angle": p["cut_angle"], "position_mm": pos,
			})
	for s in glass["sheets"]:
		plan.append("glass_sheets", {
			"sheet_no": s["sheet_no"], "glass_specification": s["spec"], "sheet_width_mm": s["w"], "sheet_height_mm": s["h"], "piece_count": len(s["pieces"]),
			"used_area_sqm": s["used_sqm"], "utilisation_percent": s["utilisation_percent"],
		})
		for q in s["pieces"]:
			plan.append("glass_pieces", {
				"sheet_no": s["sheet_no"], "glass_specification": s["spec"], "opening_ref": q["opening_ref"], "element": q["element"], "width_mm": q["w"],
				"height_mm": q["h"], "x_mm": q["x"], "y_mm": q["y"], "rotated": 1 if q["rotated"] else 0,
			})
	plan.flags.ignore_permissions = True
	if plan.is_new():
		plan.insert()
	else:
		plan.save()
	return plan


def release(order):
	"""Commit the plan: the offcuts it uses are taken from the register and the offcuts it makes are registered."""
	frappe.db.get_value("NXG Cutting Plan", order.cutting_plan, "name", for_update=True)  # row lock: two releases cannot take the same offcut
	plan = frappe.get_doc("NXG Cutting Plan", order.cutting_plan)
	if plan.status != "Draft":
		frappe.throw(_("Only a draft cutting plan can be released"))
	if cint(plan.unplaced_count):
		frappe.throw(_("{0} piece(s) cannot be cut. Fix the problems listed on the cutting plan and plan again.").format(plan.unplaced_count))
	opening_inputs(order.sales_order)  # throws when a configuration changed since the plan was made
	used = [b.offcut for b in plan.bars if b.source == "Offcut" and b.offcut]
	for name in used:
		if frappe.db.get_value("NXG Offcut", name, "status") != "Available":
			frappe.throw(_("Offcut {0} is no longer available. Plan the cutting again.").format(name))
	for name in used:
		frappe.db.set_value("NXG Offcut", name, {"status": "Used", "used_in_plan": plan.name})
	made = 0
	for b in plan.bars:
		if b.remainder_kind == "Reusable Offcut":
			frappe.get_doc({
				"doctype": "NXG Offcut", "profile": b.profile, "colour_finish": b.colour_finish, "length_mm": b.remainder_mm, "status": "Available",
				"company": plan.company, "source_plan": plan.name, "source_order": order.name,
			}).insert(ignore_permissions=True)
			made += 1
	plan.status, plan.released_on, plan.released_by, plan.offcuts_created = "Released", now_datetime(), frappe.session.user, made
	plan.flags.ignore_permissions = True
	plan.save()


def reopen(order):
	"""Take a released plan back to draft: offcuts it used return to the register, offcuts it made are cancelled (if still unused)."""
	frappe.db.get_value("NXG Cutting Plan", order.cutting_plan, "name", for_update=True)
	plan = frappe.get_doc("NXG Cutting Plan", order.cutting_plan)
	made =frappe.get_all("NXG Offcut", filters={"source_plan": plan.name}, fields=["name", "status"])
	busy = [m.name for m in made if m.status not in ("Available", "Cancelled")]
	if busy:
		frappe.throw(_("Offcut {0} made by this plan has already been used or scrapped, so the plan cannot be reopened.").format(", ".join(busy)))
	for m in made:
		if m.status == "Available":
			frappe.db.set_value("NXG Offcut", m.name, "status", "Cancelled")
	for name in frappe.get_all("NXG Offcut", filters={"used_in_plan": plan.name, "status": "Used"}, pluck="name"):
		frappe.db.set_value("NXG Offcut", name, {"status": "Available", "used_in_plan": None})
	plan.status, plan.released_on, plan.released_by = "Draft", None, None
	plan.flags.ignore_permissions = True
	plan.save()
