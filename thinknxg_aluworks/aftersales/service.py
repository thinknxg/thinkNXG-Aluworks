"""Database-backed warranty and service requests."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, today

from thinknxg_aluworks.aftersales import rules


def settings():
	return frappe.get_cached_doc("NXG Aluworks Settings")


# ---------------------------------------------------------------- warranty
def terms_of(product_system):
	rows = frappe.get_all(
		"NXG Warranty Terms", filters={"disabled": 0},
		fields=["name", "product_system", "disabled", "frame_years", "glass_years", "hardware_years", "finish_years", "installation_years", "terms_text"], limit_page_length=0,
	)
	return rules.pick_terms(rows, product_system)


def opening_system(project_opening):
	return frappe.db.get_value("NXG Product Configuration", {"project_opening": project_opening, "status": "Approved"}, "product_system")


def compute_warranty(doc):
	"""Controller validate: dates from the terms, status from the dates, facts from the job."""
	terms = frappe.db.get_value(
		"NXG Warranty Terms", doc.terms, ["frame_years", "glass_years", "hardware_years", "finish_years", "installation_years", "terms_text"], as_dict=True,
	)
	if not terms:
		frappe.throw(_("Warranty terms {0} were not found").format(doc.terms))
	dates = rules.cover_dates(doc.start_date, terms)
	for comp, field in rules.DATE_FIELD.items():
		doc.set(field, dates[comp])
	doc.last_cover_date = rules.last_cover(dates)
	doc.terms_text = terms.terms_text
	if doc.installation_job:
		job = frappe.db.get_value("NXG Installation Job", doc.installation_job, ["sales_order", "company", "customer_name", "project_name"], as_dict=True)
		if job:
			doc.sales_order, doc.company, doc.customer_name, doc.project_name = job.sales_order, job.company, job.customer_name, job.project_name
	if doc.project_opening:
		doc.opening_ref = frappe.db.get_value("NXG Project Opening", doc.project_opening, "opening_ref")
	doc.title = f"{doc.opening_ref or doc.sales_order} warranty"
	doc.status = rules.status_for(doc.status, dates, today())


def issue_for_job(job):
	"""One warranty per installed opening of a handed-over job. Existing warranties are kept. Returns the names made."""
	made = []
	start = getdate(job.handed_over_on) if job.handed_over_on else getdate(today())
	skipped = []
	for o in job.openings:
		if frappe.db.exists("NXG Warranty", {"installation_job": job.name, "project_opening": o.project_opening, "status": ["!=", "Void"]}):
			continue
		terms = terms_of(opening_system(o.project_opening))
		if not terms:
			skipped.append(o.opening_ref)
			continue
		doc = frappe.get_doc({"doctype": "NXG Warranty", "installation_job": job.name, "project_opening": o.project_opening, "terms": terms["name"], "start_date": start})
		doc.insert(ignore_permissions=True)
		made.append(doc.name)
	if skipped:
		frappe.msgprint(
			_("No warranty terms found for {0}. Create Warranty Terms, then use Issue Warranties on the installation job.").format(", ".join(skipped)),
			indicator="orange", alert=True,
		)
	return made


def void_warranty(doc, reason):
	if doc.status == "Void":
		frappe.throw(_("This warranty is already void"))
	if not (reason or "").strip():
		frappe.throw(_("Say why the warranty is void"))
	doc.status, doc.void_reason = "Void", reason.strip()
	doc.flags.ignore_permissions = True
	doc.save()


def expire_warranties():
	"""Daily: Active warranties whose last cover day has passed become Expired."""
	for name in frappe.get_all("NXG Warranty", filters={"status": "Active", "last_cover_date": ["<", today()]}, pluck="name"):
		frappe.db.set_value("NXG Warranty", name, "status", "Expired")


# ---------------------------------------------------------------- service requests
def warranty_dates(warranty):
	row = frappe.db.get_value("NXG Warranty", warranty, list(rules.DATE_FIELD.values()) + ["status", "void_reason"], as_dict=True)
	if not row:
		frappe.throw(_("Warranty {0} was not found").format(warranty))
	return row, {c: rules.as_date(row.get(f)) for c, f in rules.DATE_FIELD.items()}


def check_request(doc):
	"""Controller validate: facts, warranty verdict and the charge decision."""
	facts = frappe.db.get_value("NXG Warranty", doc.warranty, ["sales_order", "project_opening", "opening_ref", "company", "customer_name"], as_dict=True)
	if not facts:
		frappe.throw(_("Warranty {0} was not found").format(doc.warranty))
	doc.sales_order, doc.project_opening, doc.opening_ref, doc.company, doc.customer_name = facts.sales_order, facts.project_opening, facts.opening_ref, facts.company, facts.customer_name
	doc.title = f"{doc.opening_ref} {doc.component or ''}: {(doc.description or '')[:40]}"
	if doc.status in ("Open", "Scheduled", "In Progress"):
		row, dates = warranty_dates(doc.warranty)
		doc.verdict, doc.verdict_note = rules.verdict(row.status, dates, doc.component, doc.reported_on, row.void_reason)
		if doc.is_new() and not (doc.charge_reason or "").strip():
			doc.chargeable = 1 if doc.verdict == rules.OUT_COVER else 0
		problem = rules.charge_problem(doc.verdict, doc.chargeable, doc.charge_reason)
		if problem:
			frappe.throw(problem)
		if not doc.chargeable:
			doc.charge_amount = 0


def set_status(doc, status, resolution=None):
	problem = rules.step_problem(doc.status, status)
	if problem:
		frappe.throw(problem)
	if status == "Resolved":
		problem = rules.resolve_problem([{"work_done": v.work_done} for v in doc.visits])
		if problem:
			frappe.throw(problem)
		if not (resolution or doc.resolution or "").strip():
			frappe.throw(_("Describe the resolution"))
		doc.resolution = (resolution or doc.resolution).strip()
		doc.resolved_on = today()
	if status == "Closed":
		problem = rules.close_problem(doc.chargeable, doc.charge_amount, doc.sales_invoice)
		if problem:
			frappe.throw(problem)
	doc.status = status
	doc.flags.ignore_permissions = True
	doc.save()


def schedule_visit(doc, visit_date, technician):
	if doc.status in ("Closed", "Cancelled"):
		frappe.throw(_("This request is {0}").format(doc.status.lower()))
	doc.append("visits", {"visit_date": visit_date, "technician": technician})
	if doc.status == "Open":
		doc.status = "Scheduled"
	doc.flags.ignore_permissions = True
	doc.save()


def invoice(doc):
	"""A draft Sales Invoice for chargeable work."""
	item = settings().service_item
	problem = rules.invoice_problem(doc.chargeable, doc.charge_amount, doc.sales_invoice, doc.status, item)
	if problem:
		frappe.throw(problem)
	order = frappe.db.get_value("Sales Order", doc.sales_order, ["customer", "company", "currency"], as_dict=True)
	if not order:
		frappe.throw(_("Sales Order {0} was not found").format(doc.sales_order))
	from thinknxg_aluworks.tax import service as tax

	inv = frappe.get_doc({
		"doctype": "Sales Invoice", "customer": order.customer, "company": order.company, "currency": order.currency, "posting_date": today(),
		"due_date": add_days(today(), 30), "nxg_service_request": doc.name,
		"items": [{"item_code": item, "qty": 1, "rate": doc.charge_amount, "description": f"Service {doc.name}: {doc.opening_ref} {doc.component}. {doc.resolution or doc.description}"}],
	})
	template = tax.template_for(order.company, "sales")
	if template:
		inv.taxes_and_charges = template
	inv.flags.ignore_permissions = True
	inv.insert()
	doc.sales_invoice = inv.name
	doc.flags.ignore_permissions = True
	doc.save()
	return inv.name
