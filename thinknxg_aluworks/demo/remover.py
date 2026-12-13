"""Removes the demonstration dataset: everything in the demo company plus the demo masters and users.

Submitted accounting and stock documents are cancelled first, so the ledgers reverse cleanly, and then deleted.
Documents of other companies are never touched. The company itself, its chart of accounts and its tax setup stay,
so the demo can be loaded again.
"""

import frappe

from . import data as D

NXG_BY_COMPANY = [
	"NXG Budget Revision Request", "NXG BOQ Revision Request", "NXG Project Revision", "NXG Project Budget", "NXG Project BOQ", "NXG Service Request", "NXG Warranty", "NXG Installation Job", "NXG Dispatch Note", "NXG QC Inspection", "NXG Offcut",
	"NXG Cutting Plan", "NXG Production Order", "NXG Material Requirement", "NXG Quotation", "NXG Estimate",
	"NXG Product Configuration", "NXG Site Survey", "NXG Project Opening", "NXG Enquiry", "NXG EInvoice Record",
]
# cancelled in this order so every document is cancelled before the ones it depends on
ERP_CANCEL_ORDER = [
	"Payment Entry", "Sales Invoice", "Delivery Note", "Purchase Invoice", "Purchase Receipt", "Purchase Order", "Stock Entry",
	"Sales Order", "Quotation", "Material Request", "Stock Reconciliation", "Journal Entry",
]


def _names(doctype, filters):
	return frappe.get_all(doctype, filters=filters, pluck="name", order_by="creation desc", limit_page_length=0)


def _raw_delete(doctype, names):
	"""Delete thinkNXG documents without their controllers, which protect fixed snags, submitted surveys and so on."""
	if not names:
		return
	meta = frappe.get_meta(doctype)
	for table in meta.get_table_fields():
		frappe.db.delete(table.options, {"parent": ["in", names], "parenttype": doctype})
	frappe.db.delete(doctype, {"name": ["in", names]})
	frappe.db.delete("Version", {"ref_doctype": doctype, "docname": ["in", names]})
	frappe.db.delete("Comment", {"reference_doctype": doctype, "reference_name": ["in", names]})
	frappe.db.delete("Activity Log", {"reference_doctype": doctype, "reference_name": ["in", names]})
	frappe.db.commit()


NOTE = "note: "  # recorded in the log, not counted as a failure: the document was removed all the same


def _purge(doctype, names, problems=None):
	"""Cancel and delete accounting documents one at a time. Every document is committed on its own: a rollback after one that cannot be
	cancelled used to undo the deletions of all the documents before it in the batch, which left most of the demo data behind."""
	if doctype.startswith("NXG "):
		return _raw_delete(doctype, names)
	for name in names:
		try:
			frappe.db.savepoint("nxg_demo_doc")
			doc = frappe.get_doc(doctype, name)
			doc.flags.ignore_permissions = True
			if doc.docstatus == 1:
				try:
					doc.cancel()
				except Exception as exc:
					frappe.db.rollback(save_point="nxg_demo_doc")
					if problems is not None:
						problems.append(f"{NOTE}{doctype} {name} could not be cancelled, removed as it stood: {str(exc)[:120]}")
					frappe.db.set_value(doctype, name, "docstatus", 2, update_modified=False)
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True, delete_permanently=True)
			frappe.db.commit()
		except Exception as exc:
			frappe.db.rollback()
			if problems is not None:
				problems.append(f"{doctype} {name} was not removed: {str(exc)[:160]}")


def remove_leftover_projects():
	"""Delete the thinkNXG ERP Projects of the demo company. Each BOQ creates one, named after the sales order, and a second load fails on the
	duplicate name when they are left behind. Returns the number deleted."""
	company = D.COMPANY["name"]
	if not frappe.db.exists("Company", company):
		return 0
	names = _names("Project", {"company": company})
	for name in names:
		try:
			frappe.delete_doc("Project", name, force=True, ignore_permissions=True, delete_permanently=True)
		except Exception:
			frappe.db.rollback()
			frappe.db.delete("Task", {"project": name})
			frappe.db.delete("Project", {"name": name})
	frappe.db.commit()
	return len(names)


def removable_summary():
	company = D.COMPANY["name"]
	out = {}
	for dt in NXG_BY_COMPANY + ERP_CANCEL_ORDER:
		if frappe.db.has_column(dt, "company") or dt in NXG_BY_COMPANY:
			n = frappe.db.count(dt, {"company": company}) if frappe.get_meta(dt).has_field("company") else 0
			if n:
				out[dt] = n
	return out


def _console_progress(done, total, label):
	import sys

	width = 30
	filled = int(width * done / max(total, 1))
	sys.stdout.write(f"\r[{'#' * filled}{'.' * (width - filled)}] {done}/{total} {int(100 * done / max(total, 1)):3d}%  {label}".ljust(100) + ("\n" if done >= total else ""))
	sys.stdout.flush()


def remove_demo(progress=None):
	"""Remove the demonstration data. A step that fails is recorded and the rest carries on; the problems and whatever is still left come back as
	a list of strings (empty when everything is gone)."""
	if progress is None:
		progress = _console_progress
	frappe.flags.mute_emails = True
	frappe.flags.in_demo_remove = True
	company = D.COMPANY["name"]
	problems = []
	steps = len(NXG_BY_COMPANY) + len(ERP_CANCEL_ORDER) + 4
	done = 0

	def tick(label):
		nonlocal done
		done += 1
		if progress:
			progress(done, steps, label)

	def step(label, fn, *args):
		try:
			return fn(*args)
		except Exception as exc:
			frappe.db.rollback()
			problems.append(f"{label}: {str(exc)[:200]}")
			frappe.log_error(title=f"thinkNXG Aluworks demo removal: {label}")

	# references that live outside the company filter
	enquiries = _names("NXG Enquiry", {"company": company})
	leads = [x for x in frappe.get_all("NXG Enquiry", {"name": ["in", enquiries or [""]]}, ["lead", "prospect"]) if x]
	jobs = _names("NXG Installation Job", {"company": company})
	reqs = _names("NXG Material Requirement", {"company": company})
	if jobs:
		step("Snags", _purge, "NXG Snag", _names("NXG Snag", {"installation_job": ["in", jobs]}))
	if reqs:
		step("Stock Reservations", _purge, "NXG Stock Reservation", _names("NXG Stock Reservation", {"requirement": ["in", reqs]}))
	# the thinkNXG records that point at accounting documents come first
	for dt in NXG_BY_COMPANY[:14]:
		step(dt, _purge, dt, _names(dt, {"company": company}))
		tick(dt)
	# accounting and stock documents of the demo company
	for dt in ERP_CANCEL_ORDER:
		if frappe.get_meta(dt).has_field("company"):
			step(dt, _purge, dt, _names(dt, {"company": company}), problems)
		tick(dt)
	# a document that was linked to a later one is only free once that one is gone: go over the list once more
	for dt in ERP_CANCEL_ORDER:
		if frappe.get_meta(dt).has_field("company") and frappe.db.count(dt, {"company": company}):
			step(dt, _purge, dt, _names(dt, {"company": company}), problems)
	for dt in NXG_BY_COMPANY[14:]:
		step(dt, _purge, dt, _names(dt, {"company": company}))
		tick(dt)
	for lead, prospect in [(x.get("lead"), x.get("prospect")) for x in leads]:
		if prospect and frappe.db.exists("Prospect", prospect):
			step("Prospect", lambda: frappe.delete_doc("Prospect", prospect, force=True, ignore_permissions=True))
		if lead and frappe.db.exists("Lead", lead):
			step("Lead", lambda: frappe.delete_doc("Lead", lead, force=True, ignore_permissions=True))
	# every voucher of the demo company is gone by now, so its ledgers go with them (a document that could not be cancelled leaves live entries)
	for dt in ("GL Entry", "Stock Ledger Entry", "Payment Ledger Entry"):
		frappe.db.delete(dt, {"company": company})
	from .loader import discard_queued_mail

	discard_queued_mail()
	step("Projects", remove_leftover_projects)
	frappe.db.commit()
	# masters
	step("Masters", _remove_masters)
	tick("Masters")
	frappe.db.commit()
	tick("Done")
	problems = [p for p in problems if not p.startswith(NOTE)]
	left = removable_summary()
	if left:
		problems.append("Still on the site: " + ", ".join(f"{k} {v}" for k, v in left.items()))
	return problems


def _remove_masters():
	customers = [c[0] for c in D.CUSTOMERS.values()]
	for name in customers:
		for dt in ("Address", "Contact"):
			for n in frappe.get_all("Dynamic Link", {"link_doctype": "Customer", "link_name": name, "parenttype": dt}, pluck="parent"):
				frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
		if frappe.db.exists("Customer", name):
			frappe.delete_doc("Customer", name, force=True, ignore_permissions=True)
	for name, *_ in D.SUPPLIERS:
		if frappe.db.exists("Supplier", name):
			frappe.delete_doc("Supplier", name, force=True, ignore_permissions=True)
	for tpl in frappe.get_all("NXG Configuration Template", {"template_name": "GGA Sliding Window Standard"}, pluck="name"):
		frappe.delete_doc("NXG Configuration Template", tpl, force=True, ignore_permissions=True)
	for sheet in frappe.get_all("NXG Cost Sheet", {"sheet_name": "GGA Rates 2026"}, pluck="name"):
		_purge("NXG Cost Sheet", [sheet])
	for dt, field, values in (
		("NXG QC Template", "template_name", ["Aluminium Fabrication Check", "Aluminium Final Check", "Door Final Check"]),
		("NXG Warranty Terms", "terms_name", [t[0] for t in D.WARRANTY_TERMS]),
		("NXG Calculation Rule", "product_system", [s[0] for s in D.SYSTEMS.values()]),
		("NXG Profile Master", "profile_code", [p[0] for p in D.PROFILES]),
		("NXG Hardware Master", "hardware_code", [h[0] for h in D.HARDWARE]),
		("NXG Glass Specification", "spec_name", [g[0] for g in D.GLASS]),
		("NXG Product Series", "product_system", [s[0] for s in D.SYSTEMS.values()]),
		("NXG Product System", "system_name", [s[0] for s in D.SYSTEMS.values()]),
		("NXG Layout Template", "template_name", [l[0] for l in D.LAYOUT_EXTRA]),
		("NXG Colour Finish", "finish_name", [f[0] for f in D.FINISHES]),
	):
		_raw_delete(dt, frappe.get_all(dt, {field: ["in", values]}, pluck="name"))
	codes = [f"AL-{p[0]}" for p in D.PROFILES] + [h[0] for h in D.HARDWARE] + [a[0] for a in D.ACCESSORIES] + [D.SERVICE_ITEM[0]]
	codes += [i for i in frappe.get_all("Item", {"item_code": ["like", "GL-%"]}, pluck="name")]
	for code in codes:
		if frappe.db.exists("Item", code):
			frappe.delete_doc("Item", code, force=True, ignore_permissions=True)
	settings = frappe.get_doc("NXG Aluworks Settings")
	if settings.service_item == D.SERVICE_ITEM[0]:
		settings.service_item = None
		settings.flags.ignore_permissions = True
		settings.save()
	for key, (full, email, roles) in D.USERS.items():
		if frappe.db.exists("User", email):
			frappe.delete_doc("User", email, force=True, ignore_permissions=True)
