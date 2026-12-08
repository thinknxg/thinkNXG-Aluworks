"""Database-backed dispatch and installation."""

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import now_datetime

from thinknxg_aluworks.delivery import rules
from thinknxg_aluworks.quality import service as quality

COUNTED = ("Dispatched", "Delivered")


def settings():
	return frappe.get_cached_doc("NXG Aluworks Settings")


def production_order_of(sales_order):
	name = frappe.db.get_value("NXG Production Order", {"sales_order": sales_order, "status": ["!=", "Cancelled"]}, "name", order_by="creation desc")
	if not name:
		frappe.throw(_("Sales Order {0} has no production order").format(sales_order))
	return name


def order_openings(production_order):
	rows = frappe.get_all(
		"NXG Production Opening", filters={"parent": production_order, "parenttype": "NXG Production Order"},
		fields=["project_opening", "opening_ref", "location", "quantity", "stage"], order_by="idx asc", limit_page_length=0,
	)
	return {r.project_opening: r for r in rows}


def _sum_lines(sales_order, statuses, exclude=None):
	n = frappe.qb.DocType("NXG Dispatch Note")
	l = frappe.qb.DocType("NXG Dispatch Line")
	q = (
		frappe.qb.from_(l).join(n).on(l.parent == n.name)
		.select(l.project_opening, Sum(l.quantity).as_("qty"))
		.where(n.sales_order == sales_order).where(n.status.isin(list(statuses))).groupby(l.project_opening)
	)
	if exclude:
		q = q.where(n.name != exclude)
	return {r.project_opening: int(r.qty or 0) for r in q.run(as_dict=True)}


def sales_order_facts(sales_order):
	so = frappe.db.get_value("Sales Order", sales_order, ["name", "company", "docstatus", "customer", "customer_name", "shipping_address", "nxg_quotation"], as_dict=True)
	if not so:
		frappe.throw(_("Sales Order {0} was not found").format(sales_order))
	if so.docstatus == 2:
		frappe.throw(_("Sales Order {0} is cancelled").format(sales_order))
	if not so.nxg_quotation:
		frappe.throw(_("Sales Order {0} was not made from an Aluworks quotation").format(sales_order))
	return so


# ---------------------------------------------------------------- dispatch
def check_note(doc):
	"""Controller validate: facts, line quantities and the quantity limits."""
	so = sales_order_facts(doc.sales_order)
	order = production_order_of(doc.sales_order)
	doc.production_order, doc.company, doc.customer, doc.customer_name = order, so.company, so.customer, so.customer_name
	doc.project_name = frappe.db.get_value("NXG Quotation", so.nxg_quotation, "project_name")
	doc.title = f"{doc.sales_order} dispatch"
	if not doc.delivery_address:
		doc.delivery_address = frappe.db.get_value("Address", so.shipping_address, "address_line1") if so.shipping_address else None
	openings = order_openings(order)
	ordered = {k: int(v.quantity or 0) for k, v in openings.items()}
	before = _sum_lines(doc.sales_order, COUNTED, exclude=doc.name)
	for l in doc.lines:
		o = openings.get(l.project_opening)
		if o:
			l.opening_ref, l.location, l.ordered, l.previously = o.opening_ref, o.location, o.quantity, before.get(l.project_opening, 0)
	problems = rules.dispatch_problems(
		[{"project_opening": l.project_opening, "opening_ref": l.opening_ref, "quantity": l.quantity} for l in doc.lines], ordered, before, {}, {}, False, final_checks=False,
	)
	if problems and doc.status in ("Draft", "Dispatched"):
		frappe.throw("<br>".join(problems), title=_("Check the dispatch note"))


def fill_lines(doc):
	"""Load every Ready opening that is still to be sent, in full."""
	order = production_order_of(doc.sales_order)
	openings = order_openings(order)
	before = _sum_lines(doc.sales_order, COUNTED)
	for k, o in openings.items():
		left = max(int(o.quantity or 0) - before.get(k, 0), 0)
		if left and o.stage == "Ready":
			doc.append("lines", {"project_opening": k, "quantity": left})


def final_status(production_order, openings):
	return {k: quality.latest_status(production_order, k, "Final") for k in openings}


def dispatch(doc):
	if doc.status != "Draft":
		frappe.throw(_("Only a draft dispatch note can be dispatched"))
	so = sales_order_facts(doc.sales_order)
	if so.docstatus != 1:
		frappe.throw(_("Submit Sales Order {0} before dispatching against it").format(doc.sales_order))
	openings = order_openings(doc.production_order)
	ordered = {k: int(v.quantity or 0) for k, v in openings.items()}
	problems = rules.dispatch_problems(
		[{"project_opening": l.project_opening, "opening_ref": l.opening_ref, "quantity": l.quantity} for l in doc.lines], ordered,
		_sum_lines(doc.sales_order, COUNTED, exclude=doc.name), {k: v.stage for k, v in openings.items()},
		final_status(doc.production_order, openings), bool(settings().require_final_qc),
	)
	if problems:
		frappe.throw("<br>".join(problems), title=_("This note cannot go out"))
	doc.delivery_note = make_delivery_note(doc)
	doc.status, doc.dispatched_on = "Dispatched", now_datetime()
	doc.flags.ignore_permissions = True
	doc.save()


def make_delivery_note(doc):
	"""A draft thinkNXG ERP Delivery Note for the loaded openings, mapped from the Sales Order."""
	from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note as mapper

	from thinknxg_aluworks.production.service import switch_to_finished_items

	switch_to_finished_items(doc.sales_order)
	dn = mapper(doc.sales_order)
	want = {l.project_opening: int(l.quantity) for l in doc.lines}
	by_detail = {r.name: r.nxg_project_opening for r in frappe.get_all("Sales Order Item", filters={"parent": doc.sales_order}, fields=["name", "nxg_project_opening"])}
	keep = []
	for item in dn.items:
		opening = by_detail.get(item.so_detail)
		if opening in want:
			item.qty = want[opening]
			keep.append(item)
	if not keep:
		frappe.throw(_("None of the loaded openings has an open line on Sales Order {0}").format(doc.sales_order))
	for i, item in enumerate(keep, 1):
		item.idx = i
	dn.items = keep
	dn.flags.ignore_permissions = True
	dn.insert()
	return dn.name


def deliver(doc, received_by):
	if doc.status != "Dispatched":
		frappe.throw(_("Only a dispatched note can be marked delivered"))
	if not (received_by or "").strip():
		frappe.throw(_("Enter who received the delivery"))
	doc.status, doc.received_by, doc.received_on = "Delivered", received_by.strip(), now_datetime()
	doc.flags.ignore_permissions = True
	doc.save()


def cancel_note(doc):
	if doc.status not in ("Draft", "Dispatched"):
		frappe.throw(_("A {0} note cannot be cancelled").format(doc.status.lower()))
	if doc.delivery_note:
		docstatus = frappe.db.get_value("Delivery Note", doc.delivery_note, "docstatus")
		if docstatus == 1:
			frappe.throw(_("Cancel Delivery Note {0} first").format(doc.delivery_note))
		draft = doc.delivery_note if docstatus == 0 else None
		doc.delivery_note = None
	else:
		draft = None
	doc.status = "Cancelled"
	doc.flags.ignore_permissions = True
	doc.save()
	if draft:
		frappe.delete_doc("Delivery Note", draft, ignore_permissions=True)


# ---------------------------------------------------------------- installation
def delivered(sales_order):
	return _sum_lines(sales_order, ("Delivered",))


def busy_openings(sales_order, exclude=None):
	rows = frappe.db.sql(
		"""select o.project_opening, j.name from `tabNXG Installation Opening` o join `tabNXG Installation Job` j on o.parent = j.name
		where j.sales_order = %s and j.status not in ('Completed', 'Cancelled') and j.name != %s""",
		(sales_order, exclude or ""),
	)
	return {r[0]: r[1] for r in rows}


def open_snag_count(job):
	if not job:
		return 0
	return frappe.db.count("NXG Snag", {"installation_job": job, "status": ["!=", "Closed"]})


def _plain(doc):
	return [{"project_opening": o.project_opening, "opening_ref": o.opening_ref, "quantity": o.quantity, "status": o.status} for o in doc.openings]


def check_job(doc):
	"""Controller validate."""
	so = sales_order_facts(doc.sales_order)
	doc.company, doc.customer_name = so.company, so.customer_name
	doc.project_name = frappe.db.get_value("NXG Quotation", so.nxg_quotation, "project_name")
	doc.title = f"{doc.sales_order} installation"
	order = production_order_of(doc.sales_order)
	openings = order_openings(order)
	for o in doc.openings:
		info = openings.get(o.project_opening)
		if info:
			o.opening_ref, o.location, o.quantity = info.opening_ref, info.location, info.quantity
	if doc.status not in rules.DONE_JOB:
		problems = rules.install_problems(_plain(doc), {k: int(v.quantity or 0) for k, v in openings.items()}, delivered(doc.sales_order), busy_openings(doc.sales_order, doc.name))
		if problems:
			frappe.throw("<br>".join(problems), title=_("Check the installation job"))
	doc.open_snags = open_snag_count(doc.name) if doc.name else 0
	doc.progress_percent = rules.install_progress(_plain(doc))
	doc.status = rules.job_status(doc.status, _plain(doc), doc.open_snags)


def fill_job(doc):
	"""Every fully delivered opening that is not on another open job."""
	order = production_order_of(doc.sales_order)
	openings = order_openings(order)
	got, busy = delivered(doc.sales_order), busy_openings(doc.sales_order)
	for k, o in openings.items():
		if got.get(k, 0) >= int(o.quantity or 0) and k not in busy:
			doc.append("openings", {"project_opening": k})
	if not doc.openings:
		frappe.throw(_("No delivered opening of Sales Order {0} is free to install").format(doc.sales_order))


def set_opening_status(doc, opening, status):
	if doc.status in rules.DONE_JOB:
		frappe.throw(_("This job is {0}").format(doc.status.lower()))
	row = next((o for o in doc.openings if o.name == opening or o.opening_ref == opening), None)
	if not row:
		frappe.throw(_("Opening {0} is not on this job").format(opening))
	if status not in rules.INSTALL_WEIGHT:
		frappe.throw(_("{0} is not an installation status").format(status))
	row.status = status
	row.installed_on = now_datetime() if status == "Installed" else None
	doc.flags.ignore_permissions = True
	doc.save()


def hand_over(doc, signatory, notes):
	if doc.status in rules.DONE_JOB:
		frappe.throw(_("This job is {0}").format(doc.status.lower()))
	if not (signatory or "").strip():
		frappe.throw(_("Enter the name of the person accepting the handover"))
	problem = rules.handover_problem(_plain(doc), open_snag_count(doc.name))
	if problem:
		frappe.throw(problem)
	doc.customer_signatory, doc.handover_notes, doc.handed_over_on = signatory.strip(), notes, now_datetime()
	doc.status = "Completed"
	doc.flags.ignore_permissions = True
	doc.save()
	if settings().auto_issue_warranty:
		from thinknxg_aluworks.aftersales import service as aftersales

		aftersales.issue_for_job(doc)


def cancel_job(doc):
	if doc.status in rules.DONE_JOB:
		frappe.throw(_("This job is {0}").format(doc.status.lower()))
	if any(o.status != "Pending" for o in doc.openings):
		frappe.throw(_("Fitting has started. Move the openings back to Pending first."))
	doc.status = "Cancelled"
	doc.flags.ignore_permissions = True
	doc.save()


def refresh_job(job):
	if job and frappe.db.exists("NXG Installation Job", job):
		doc = frappe.get_doc("NXG Installation Job", job)
		doc.flags.ignore_permissions = True
		doc.save()


def add_snag(job, opening, description, severity):
	j = frappe.get_doc("NXG Installation Job", job)
	if j.status in rules.DONE_JOB:
		frappe.throw(_("This job is {0}").format(j.status.lower()))
	snag = frappe.get_doc({
		"doctype": "NXG Snag", "installation_job": job, "project_opening": opening or None, "description": description, "severity": severity or "Minor",
	})
	snag.insert(ignore_permissions=True)
	return snag.name


def move_snag(snag, status, resolution=None):
	doc = frappe.get_doc("NXG Snag", snag)
	problem = rules.snag_step_problem(doc.status, status)
	if problem:
		frappe.throw(problem)
	user, now = frappe.session.user, now_datetime()
	if status == "Fixed":
		doc.fixed_by, doc.fixed_on, doc.resolution = user, now, resolution
	elif status == "Closed":
		doc.closed_by, doc.closed_on = user, now
		if resolution:
			doc.resolution = resolution
	else:
		doc.fixed_by = doc.fixed_on = None
	doc.status = status
	doc.flags.ignore_permissions = True
	doc.save()
