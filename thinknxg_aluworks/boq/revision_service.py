"""BOQ Revision Request service: loading rows, comparing, applying an approved revision to the BOQ."""

import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.boq import rules as boq_rules
from thinknxg_aluworks.boq import service as boq_service
from thinknxg_aluworks.procurement import rules as procurement_rules
from thinknxg_aluworks.boq import revision_rules as rules

APPLY_STATES = ("Approved", "Material Request Created", "Partially Procured", "Completed")


def user_roles(user=None):
	return frappe.get_roles(user or frappe.session.user)


def check_role(action):
	if not rules.may(action, user_roles()):
		frappe.throw(_("You are not allowed to do this on a BOQ Revision Request"))


def lock_boq(boq):
	frappe.db.sql("select name from `tabNXG Project BOQ` where name = %s for update", boq)


def open_requests(boq, exclude=None):
	filters = {"boq": boq, "status": ["in", list(rules.OPEN)]}
	if exclude:
		filters["name"] = ["!=", exclude]
	return frappe.get_all("NXG BOQ Revision Request", filters=filters, pluck="name")


def old_values(row):
	return {"boq_row": row.name, "item_code": row.item_code, "item_name": row.item_name, "uom": row.uom, "warehouse": row.warehouse,
			"old_qty": flt(row.boq_qty), "old_rate": flt(row.rate), "old_amount": flt(row.amount), "requested_qty": flt(row.requested_qty)}


def load_rows(doc, boq):
	"""Replace the revision's rows with the BOQ's current rows, each ready to be changed."""
	doc.set("items", [])
	for row in boq.items:
		values = old_values(row)
		doc.append("items", dict(values, new_qty=values["old_qty"], new_rate=values["old_rate"], new_amount=values["old_amount"], change_type="Unchanged"))


def refresh_old(doc, boq):
	"""While the revision is editable its 'previous' side follows the live BOQ. Rows the BOQ gained meanwhile are added unchanged."""
	live = {r.name: r for r in boq.items}
	seen = set()
	for row in doc.items:
		if not row.boq_row:
			continue
		if row.boq_row not in live:
			frappe.throw(_("Row {0}: {1} is no longer on the BOQ. Load the BOQ rows again.").format(row.idx, row.item_code))
		seen.add(row.boq_row)
		for k, v in old_values(live[row.boq_row]).items():
			if k not in ("item_code", "item_name", "uom", "warehouse") or not row.get(k):
				row.set(k, v)
	for name, r in live.items():
		if name not in seen:
			values = old_values(r)
			doc.append("items", dict(values, new_qty=values["old_qty"], new_rate=values["old_rate"], new_amount=values["old_amount"], change_type="Unchanged"))


def evaluate(doc, boq):
	"""Classify every row, price added rows, and fill amounts, variations and totals. Server side only: the client figures are not trusted."""
	seen = set()
	for row in doc.items:
		row.item_name = frappe.db.get_value("Item", row.item_code, "item_name") if row.item_code else row.item_name
		row.uom = row.uom or frappe.db.get_value("Item", row.item_code, "stock_uom")
		if flt(row.new_qty) < 0:
			frappe.throw(_("Row {0}: the quantity cannot be negative").format(row.idx))
		if row.boq_row and not row.remove and flt(row.new_qty) <= 0:
			frappe.throw(_("Row {0}: a quantity of 0 removes the item. Tick Remove instead.").format(row.idx))
		if not row.boq_row:
			if row.remove:
				frappe.throw(_("Row {0}: an added row cannot be removed. Delete the row.").format(row.idx))
			if flt(row.new_qty) <= 0:
				frappe.throw(_("Row {0}: give the quantity of the added item").format(row.idx))
			if not flt(row.new_rate):
				row.new_rate = boq_service.rate_for(row.item_code, doc.company, doc.currency)[0]
			row.old_qty = row.old_rate = row.old_amount = row.requested_qty = 0
		if not row.remove:
			key = (row.item_code, row.warehouse or "")
			if key in seen:
				frappe.throw(_("Row {0}: {1} appears twice for this warehouse").format(row.idx, row.item_code))
			seen.add(key)
		if row.boq_row and not row.remove:
			live = next((r for r in boq.items if r.name == row.boq_row), None)
			whole = procurement_rules.is_whole_uom(row.uom)
			if live and abs(flt(row.new_qty) - flt(row.old_qty)) > rules.EPS:
				row.new_qty = rules.split_quantity(live.shortage_qty, row.new_qty, whole)[2]
		elif not row.boq_row:
			row.new_qty = boq_rules.whole(row.new_qty, procurement_rules.is_whole_uom(row.uom))
		row.change_type = rules.classify(row)
		for k, v in rules.row_figures(row).items():
			row.set(k, v)
		if row.change_type == "Removed" and rules.removal_problem(row.requested_qty):
			frappe.throw(_("Row {0}: {1} already has {2} on Material Requests, so it cannot be removed. Reduce its quantity instead.").format(
				row.idx, row.item_code, flt(row.requested_qty)))
	for k, v in rules.summarise([r.as_dict() for r in doc.items]).items():
		doc.set(k, v)


def apply(doc):
	"""Write an approved revision into the BOQ inside one transaction. Procurement documents are not touched."""
	lock_boq(doc.boq)
	boq = frappe.get_doc("NXG Project BOQ", doc.boq)
	if boq.status not in APPLY_STATES:
		frappe.throw(_("BOQ {0} is {1}. A revision can only be applied to an approved BOQ.").format(boq.name, boq.status.lower()))
	live = {r.name: r for r in boq.items}
	live_requested = boq_service.live_requested(boq.name)
	for row in doc.items:
		if not row.boq_row:
			continue
		item = live.get(row.boq_row)
		if not item:
			frappe.throw(_("Row {0}: {1} is no longer on the BOQ. Reject this revision and prepare it again.").format(row.idx, row.item_code))
		if abs(flt(item.boq_qty) - flt(row.old_qty)) > rules.EPS or abs(flt(item.rate) - flt(row.old_rate)) > rules.EPS:
			frappe.throw(_("Row {0}: the BOQ changed after this revision was prepared. Reject it, reopen it and save to reload the BOQ.").format(row.idx))
		if row.change_type == "Removed" and rules.removal_problem(live_requested.get(row.boq_row)):
			frappe.throw(_("Row {0}: {1} now has Material Requests and cannot be removed").format(row.idx, row.item_code))

	total_before = boq.total_amount
	keys = {(r.item_code, r.warehouse or "") for r in boq.items}
	for row in doc.items:
		if row.change_type == "Unchanged":
			continue
		if row.change_type == "Removed":
			boq.remove(live[row.boq_row])
		elif row.change_type == "Modified":
			item = live[row.boq_row]
			whole = procurement_rules.is_whole_uom(item.uom)
			item.shortage_qty, item.additional_qty, _qty = rules.split_quantity(item.shortage_qty, row.new_qty, whole)
			item.rate = row.new_rate
			item.revision_request, item.project_revision = doc.name, doc.project_revision
		else:
			if (row.item_code, row.warehouse or "") in keys:
				frappe.throw(_("Row {0}: {1} is already on the BOQ for this warehouse. Change its quantity instead.").format(row.idx, row.item_code))
			boq.append("items", {"item_code": row.item_code, "uom": row.uom, "warehouse": row.warehouse, "shortage_qty": 0, "additional_qty": row.new_qty,
								 "rate": row.new_rate, "rate_source": "Manual" if flt(row.new_rate) else "", "remarks": row.remarks,
								 "revision_request": doc.name, "project_revision": doc.project_revision})
	boq.revision_no = flt(boq.revision_no) + 1
	boq.append("revisions", {"revision_no": boq.revision_no, "revised_by": frappe.session.user, "revised_on": frappe.utils.now_datetime(),
							 "reason": doc.reason, "total_before": total_before, "revision_request": doc.name})
	boq.flags.system_update = True
	boq.flags.ignore_permissions = True
	boq.save()
	boq_service.sync_boq(boq.name)
	doc.db_set("revision_no", boq.revision_no, update_modified=False)
	boq.reload()
	return boq


def refresh_revision_impact(project_revision):
	"""The material impact of a Project Revision is the net variation of every applied BOQ revision booked to it."""
	if not project_revision:
		return
	total = frappe.db.sql(
		"select coalesce(sum(net_variation), 0) from `tabNXG BOQ Revision Request` where project_revision = %s and status = 'Applied'", project_revision)[0][0]
	frappe.db.set_value("NXG Project Revision", project_revision, "material_impact", flt(total), update_modified=False)
