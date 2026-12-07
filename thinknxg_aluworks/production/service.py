"""Database-backed production orders: openings, the plan, stages and the issue of stock."""

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import now_datetime

from thinknxg_aluworks.cutting import service as cutting
from thinknxg_aluworks.procurement.service import ACTIVE, sales_order_facts, warehouses
from thinknxg_aluworks.production import rules
from thinknxg_aluworks.quality import service as quality

CLOSED = ("Cancelled", "Completed")


def quotation_openings(sales_order):
	so = sales_order_facts(sales_order)
	q = frappe.get_doc("NXG Quotation", so.nxg_quotation)
	rows = [
		{
			"project_opening": r.project_opening, "opening_ref": r.opening_ref, "location": r.location, "quantity": int(r.quantity or 0),
			"configuration": r.configuration, "stage": "Pending",
		}
		for r in q.items
		if r.configuration
	]
	return so, q, rows


def _plain(doc):
	return [{"quantity": r.quantity, "stage": r.stage} for r in doc.openings]


def check(doc):
	"""Controller validate: facts from the Sales Order, the openings, progress and status."""
	live = doc.is_new() or doc.status not in CLOSED
	if live:
		so, q, rows = quotation_openings(doc.sales_order)
		doc.company, doc.nxg_quotation, doc.enquiry = so.company, q.name, q.enquiry
		doc.customer_name, doc.project_name = so.customer_name, q.project_name
		if not doc.due_date and so.delivery_date:
			doc.due_date = so.delivery_date
		if doc.status not in CLOSED:
			clash = frappe.db.get_value("NXG Production Order", {"sales_order": doc.sales_order, "status": ["not in", list(CLOSED)], "name": ["!=", doc.name or ""]})
			if clash:
				frappe.throw(_("Sales Order {0} already has the open production order {1}").format(doc.sales_order, clash))
		if not doc.get("openings"):
			if not rows:
				frappe.throw(_("Sales Order {0} has no opening with an approved configuration").format(doc.sales_order))
			for r in rows:
				doc.append("openings", r)
		if not doc.requirement:
			doc.requirement = frappe.db.get_value("NXG Material Requirement", {"sales_order": doc.sales_order, "status": ["in", list(ACTIVE)]})
	doc.status = rules.status_for(doc.status, _plain(doc))
	doc.progress_percent = rules.progress_percent(_plain(doc))
	doc.title = f"{doc.sales_order} production"


def plan_cutting(doc):
	if doc.status not in ("Draft", "Planned"):
		frappe.throw(_("A {0} production order cannot be planned. Reopen the cutting plan first.").format(doc.status.lower()))
	built = cutting.build_plan(doc.sales_order)
	plan = cutting.save_plan(doc, built)
	doc.cutting_plan, doc.status = plan.name, "Planned"
	doc.flags.ignore_permissions = True
	doc.save()
	return plan


def release_to_workshop(doc):
	if doc.status != "Planned":
		frappe.throw(_("Plan the cutting before releasing the order"))
	if frappe.db.get_value("Sales Order", doc.sales_order, "docstatus") != 1:
		frappe.throw(_("Submit Sales Order {0} before releasing its production order").format(doc.sales_order))
	cutting.release(doc)
	doc.status = "Released"
	doc.flags.ignore_permissions = True
	doc.save()


def reopen_cutting(doc):
	if doc.status != "Released":
		frappe.throw(_("Only a released order that has not started can be reopened"))
	cutting.reopen(doc)
	doc.status = "Planned"
	doc.flags.ignore_permissions = True
	doc.save()


def set_stage(doc, opening, stage, supervisor):
	if doc.status not in rules.LIVE:
		frappe.throw(_("Release the order to the workshop before moving its openings"))
	row = next((r for r in doc.openings if r.name == opening or r.opening_ref == opening), None)
	if not row:
		frappe.throw(_("Opening {0} is not on this order").format(opening))
	problem = rules.stage_change_problem(row.stage, stage, supervisor)
	if problem:
		frappe.throw(problem)
	if rules.stage_index(stage) >= rules.stage_index("Glazing") and rules.stage_index(row.stage) < rules.stage_index("Glazing"):
		quality.require_pass(doc.name, row.project_opening, "Fabrication")
	row.stage, row.stage_on, row.stage_by = stage, now_datetime(), frappe.session.user
	doc.flags.ignore_permissions = True
	doc.save()


def cancel_order(doc):
	if doc.status in CLOSED:
		frappe.throw(_("A {0} order cannot be cancelled").format(doc.status.lower()))
	if rules.started(_plain(doc)):
		frappe.throw(_("Work has started on this order. Move its openings back to Pending first, or leave it open."))
	if doc.status == "Released":
		cutting.reopen(doc)
	if doc.cutting_plan and frappe.db.get_value("NXG Cutting Plan", doc.cutting_plan, "status") == "Draft":
		frappe.db.set_value("NXG Cutting Plan", doc.cutting_plan, "status", "Cancelled")
	doc.status = "Cancelled"
	doc.flags.ignore_permissions = True
	doc.save()


def reservations(requirement):
	t = frappe.qb.DocType("NXG Stock Reservation")
	q = (
		frappe.qb.from_(t).select(t.item, t.uom, Sum(t.quantity).as_("qty"))
		.where(t.requirement == requirement).where(t.status == "Active").groupby(t.item, t.uom).orderby(t.item)
	)
	return [r for r in q.run(as_dict=True) if (r.qty or 0) > 0]


def issue_materials(doc):
	"""A draft Material Issue stock entry for what the requirement has reserved. Submitting it consumes the reservations."""
	if doc.status not in ("Released", "In Progress"):
		frappe.throw(_("Release the order to the workshop before issuing stock"))
	if not doc.requirement:
		frappe.throw(_("This order has no open material requirement. Plan the materials first."))
	if not doc.issue_warehouse:
		frappe.throw(_("Choose the warehouse to issue from"))
	if frappe.db.get_value("Warehouse", doc.issue_warehouse, "is_group"):
		frappe.throw(_("{0} is a group warehouse. Choose a single warehouse.").format(doc.issue_warehouse))
	planned_from = frappe.db.get_value("NXG Material Requirement", doc.requirement, "warehouse")
	if planned_from and doc.issue_warehouse not in warehouses(planned_from):
		frappe.throw(_("{0} is outside {1}, where the stock was reserved").format(doc.issue_warehouse, planned_from))
	if doc.stock_entry and frappe.db.get_value("Stock Entry", doc.stock_entry, "docstatus") != 2:
		frappe.throw(_("Stock Entry {0} already exists for this order").format(doc.stock_entry))
	rows = reservations(doc.requirement)
	if not rows:
		frappe.throw(_("Nothing is reserved for this order"))
	entry = frappe.get_doc({
		"doctype": "Stock Entry", "stock_entry_type": "Material Issue", "purpose": "Material Issue", "company": doc.company,
		"nxg_production_order": doc.name, "remarks": _("Materials for {0}").format(doc.name),
		"items": [
			{"item_code": r.item, "qty": r.qty, "uom": r.uom, "stock_uom": r.uom, "conversion_factor": 1, "s_warehouse": doc.issue_warehouse}
			for r in rows
		],
	})
	entry.flags.ignore_permissions = True
	entry.insert()
	doc.stock_entry = entry.name
	doc.flags.ignore_permissions = True
	doc.save()
	return entry.name


def _consume(entry, frm, to):
	order = entry.get("nxg_production_order")
	if not order:
		return
	requirement = frappe.db.get_value("NXG Production Order", order, "requirement")
	if not requirement:
		return
	items = [i.item_code for i in entry.get("items") or []]
	if not items:
		return
	still_open = frappe.db.get_value("NXG Material Requirement", requirement, "status") in ACTIVE
	target = to if (to != "Active" or still_open) else "Released"
	for name in frappe.get_all("NXG Stock Reservation", filters={"requirement": requirement, "status": frm, "item": ["in", items]}, pluck="name"):
		frappe.db.set_value("NXG Stock Reservation", name, "status", target)


def stock_entry_submitted(doc, method=None):
	"""doc_events hook: issuing the stock of a production order consumes what was reserved for it."""
	_consume(doc, "Active", "Consumed")


def stock_entry_cancelled(doc, method=None):
	"""doc_events hook: cancelling that issue puts the reservation back (or releases it when the requirement is closed)."""
	_consume(doc, "Consumed", "Active")


def sales_order_cancelled(doc, method=None):
	"""doc_events hook: a cancelled Sales Order cancels its production order, unless work has started."""
	for name in frappe.get_all("NXG Production Order", filters={"sales_order": doc.name, "status": ["not in", list(CLOSED)]}, pluck="name"):
		order = frappe.get_doc("NXG Production Order", name)
		if rules.started(_plain(order)):
			frappe.throw(_("Production order {0} has started work and cannot be cancelled with its Sales Order").format(name))
		cancel_order(order)
