"""Database-backed quality control."""

import frappe
from frappe import _
from frappe.utils import now_datetime

from thinknxg_aluworks.quality import rules

LIVE = ("Released", "In Progress", "Completed")


def settings():
	return frappe.get_cached_doc("NXG Aluworks Settings")


def opening_row(production_order, project_opening):
	row = frappe.db.get_value(
		"NXG Production Opening", {"parent": production_order, "parenttype": "NXG Production Order", "project_opening": project_opening},
		["opening_ref", "quantity", "stage", "configuration"], as_dict=True,
	)
	if not row:
		frappe.throw(_("Opening {0} is not on production order {1}").format(project_opening, production_order))
	return row


def inspections(production_order, project_opening=None):
	filters = {"production_order": production_order}
	if project_opening:
		filters["project_opening"] = project_opening
	return frappe.get_all("NXG QC Inspection", filters=filters, fields=["name", "project_opening", "stage", "status", "inspected_on"], limit_page_length=0)


def latest_status(production_order, project_opening, stage):
	return rules.latest_status(inspections(production_order, project_opening), project_opening, stage)


def create_inspection(production_order, project_opening, stage):
	"""An open inspection of the opening at the stage (the one already open, else a new one from the template)."""
	order = frappe.db.get_value("NXG Production Order", production_order, ["name", "status", "sales_order", "company"], as_dict=True)
	if not order:
		frappe.throw(_("Production order {0} was not found").format(production_order))
	if order.status not in LIVE:
		frappe.throw(_("Release the production order before inspecting its openings"))
	row = opening_row(production_order, project_opening)
	problem = rules.stage_problem(stage, row.stage)
	if problem:
		frappe.throw(problem)
	open_one = frappe.db.get_value("NXG QC Inspection", {"production_order": production_order, "project_opening": project_opening, "stage": stage, "status": "Open"})
	if open_one:
		return open_one
	product_system = frappe.db.get_value("NXG Product Configuration", row.configuration, "product_system") if row.configuration else None
	templates = frappe.get_all("NXG QC Template", filters={"stage": stage, "disabled": 0}, fields=["name", "stage", "product_system", "disabled"], limit_page_length=0)
	tpl = rules.pick_template(templates, stage, product_system)
	if not tpl:
		frappe.throw(_("There is no {0} QC template for this product system. Create one under QC Templates.").format(stage))
	checks = frappe.get_all(
		"NXG QC Check", filters={"parent": tpl["name"], "parenttype": "NXG QC Template"},
		fields=["description", "check_type", "target_value", "tolerance", "unit", "mandatory"], order_by="idx asc", limit_page_length=0,
	)
	done = sum(1 for i in inspections(production_order, project_opening) if i.stage == stage and i.status in ("Passed", "Failed"))
	doc = frappe.get_doc({
		"doctype": "NXG QC Inspection", "production_order": production_order, "sales_order": order.sales_order, "company": order.company,
		"project_opening": project_opening, "opening_ref": row.opening_ref, "quantity": row.quantity, "stage": stage, "template": tpl["name"],
		"attempt": done + 1, "status": "Open", "lines": [dict(c) for c in checks],
	})
	doc.insert(ignore_permissions=True)
	return doc.name


def complete_inspection(doc):
	"""Work out the results and close the inspection as Passed or Failed."""
	if doc.status != "Open":
		frappe.throw(_("This inspection is already {0}").format(doc.status.lower()))
	plain = [
		{"description": l.description, "check_type": l.check_type, "target_value": l.target_value, "tolerance": l.tolerance,
		 "measured_value": l.measured_value, "result": l.result, "mandatory": l.mandatory}
		for l in doc.lines
	]
	verdict = rules.evaluate(plain)
	if verdict["status"] is None:
		frappe.throw(_("Give a result for: {0}").format(", ".join(verdict["missing"]) or _("at least one check")))
	for l, r in zip(doc.lines, verdict["results"]):
		if r:
			l.result = r
	doc.status = verdict["status"]
	doc.failed_checks = "\n".join(verdict["failed"])
	doc.inspector, doc.inspected_on = frappe.session.user, now_datetime()
	doc.flags.in_nxg_complete = True
	doc.flags.ignore_permissions = True
	doc.save()
	return doc.status


def require_pass(production_order, project_opening, stage):
	"""Used by production: the opening may move on only when its latest inspection of the stage passed (if the setting is on)."""
	if stage == "Fabrication" and not settings().require_fabrication_qc:
		return
	status = latest_status(production_order, project_opening, stage)
	if status != "Passed":
		ref = opening_row(production_order, project_opening).opening_ref
		frappe.throw(_("Opening {0} needs a passed {1} inspection first (latest: {2})").format(ref, stage, status or _("none")))
