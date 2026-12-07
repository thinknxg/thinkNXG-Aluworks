"""Database-backed opening trace."""

import frappe

from thinknxg_aluworks.delivery import service as delivery
from thinknxg_aluworks.quality import service as quality
from thinknxg_aluworks.traceability import rules

PRIORITY = {"Accepted": 0, "Issued": 1, "Approved": 2, "Pending Approval": 3, "Draft": 4, "Rejected": 5, "Expired": 6, "Superseded": 7}


def _first_parent(child, parenttype, field, value):
	rows = frappe.get_all(child, filters={field: value, "parenttype": parenttype}, fields=["parent"], order_by="creation desc", limit_page_length=0)
	seen = []
	for r in rows:
		if r.parent not in seen:
			seen.append(r.parent)
	return seen


def facts_for(opening):
	op = frappe.db.get_value("NXG Project Opening", opening, ["opening_ref", "enquiry", "active_configuration", "quantity"], as_dict=True)
	if not op:
		frappe.throw(frappe._("Opening {0} was not found").format(opening))
	f = {"opening": opening, "opening_ref": op.opening_ref, "enquiry": op.enquiry}
	if op.enquiry:
		f["enquiry_status"] = frappe.db.get_value("NXG Enquiry", op.enquiry, "status")
	cfg = op.active_configuration or frappe.db.get_value("NXG Product Configuration", {"project_opening": opening, "status": "Approved"}, "name")
	if cfg:
		f["configuration"], f["configuration_status"] = cfg, frappe.db.get_value("NXG Product Configuration", cfg, "status")
	quotes = _first_parent("NXG Quotation Item", "NXG Quotation", "project_opening", opening)
	if quotes:
		rows = frappe.get_all("NXG Quotation", filters={"name": ["in", quotes]}, fields=["name", "status", "sales_order"], limit_page_length=0)
		best = min(rows, key=lambda q: (PRIORITY.get(q.status, 9), quotes.index(q.name)))
		f["quotation"], f["quotation_status"] = best.name, best.status
	orders = _first_parent("Sales Order Item", "Sales Order", "nxg_project_opening", opening)
	live = frappe.get_all("Sales Order", filters={"name": ["in", orders], "docstatus": ["!=", 2]}, pluck="name", limit_page_length=0) if orders else []
	so = live[0] if live else None
	f["sales_order"] = so
	if so:
		pos = frappe.get_all("NXG Production Order", filters={"sales_order": so, "status": ["!=", "Cancelled"]}, pluck="name", order_by="creation desc", limit_page_length=1)
		if pos:
			f["production_order"] = pos[0]
			f["stage"] = frappe.db.get_value("NXG Production Opening", {"parent": pos[0], "project_opening": opening}, "stage")
			for key, stage in (("fabrication_qc", "Fabrication"), ("final_qc", "Final")):
				f[key] = quality.latest_status(pos[0], opening, stage)
				done = frappe.get_all("NXG QC Inspection", filters={"production_order": pos[0], "project_opening": opening, "stage": stage, "status": ["in", ["Passed", "Failed"]]},
									  pluck="name", order_by="inspected_on desc", limit_page_length=1)
				f[key + "_ref"] = done[0] if done else None
			f["ordered"] = int(frappe.db.get_value("NXG Production Opening", {"parent": pos[0], "project_opening": opening}, "quantity") or 0)
		sent = delivery._sum_lines(so, delivery.COUNTED)
		got = delivery.delivered(so)
		f["dispatched"], f["delivered"] = sent.get(opening, 0), got.get(opening, 0)
		note = frappe.db.sql(
			"""select n.name from `tabNXG Dispatch Note` n join `tabNXG Dispatch Line` l on l.parent = n.name
			where n.sales_order = %s and l.project_opening = %s and n.status in ('Dispatched', 'Delivered') order by n.creation desc limit 1""", (so, opening))
		f["dispatch_ref"] = note[0][0] if note else None
	inst = frappe.db.sql(
		"""select o.status, j.name from `tabNXG Installation Opening` o join `tabNXG Installation Job` j on o.parent = j.name
		where o.project_opening = %s and j.status != 'Cancelled' order by j.creation desc limit 1""", (opening,))
	if inst:
		f["install_status"], f["install_job"] = inst[0]
	w = frappe.db.get_value("NXG Warranty", {"project_opening": opening}, ["name", "status"], as_dict=True, order_by="creation desc")
	if w:
		f["warranty"], f["warranty_status"] = w.name, w.status
	return f


def trace(opening):
	f = facts_for(opening)
	steps = rules.build_steps(f)
	return {"opening": opening, "opening_ref": f["opening_ref"], "steps": steps, "waiting_at": rules.waiting_at(steps), "progress": rules.progress_percent(steps), "facts": f}


def openings_for(enquiry=None, sales_order=None, limit=300):
	if sales_order:
		rows = frappe.get_all("Sales Order Item", filters={"parent": sales_order, "parenttype": "Sales Order"}, fields=["nxg_project_opening"], limit_page_length=limit)
		return [r.nxg_project_opening for r in rows if r.nxg_project_opening]
	filters = {"enquiry": enquiry} if enquiry else {}
	return frappe.get_all("NXG Project Opening", filters=filters, pluck="name", order_by="enquiry, opening_ref", limit_page_length=limit)
