import frappe
from frappe import _
from frappe.desk.form.linked_with import collect_deletion_blockers, process_linked_docs_in_dependency_order

ALLOWED = ("System Manager", "thinkNXG Administrator")


LEDGERS = (("GL Entry", "voucher_type", "voucher_no"), ("Stock Ledger Entry", "voucher_type", "voucher_no"),
		   ("Payment Ledger Entry", "voucher_type", "voucher_no"))


def _drop_reversed_ledgers(doctype, name):
	"""A cancelled voucher keeps its reversing ledger rows, and thinkNXG refuses to delete a voucher that those rows point at."""
	for ledger, type_field, no_field in LEDGERS:
		if frappe.db.table_exists(ledger):
			frappe.db.delete(ledger, {type_field: doctype, no_field: name})


def _cancel_then_delete(docinfo):
	doctype, name = docinfo.get("doctype"), docinfo.get("name")
	if not frappe.db.exists(doctype, name):
		return
	if frappe.get_meta(doctype).is_submittable and frappe.db.get_value(doctype, name, "docstatus") == 1:
		frappe.get_doc(doctype, name).cancel()
	if frappe.get_meta(doctype).is_submittable and frappe.db.get_value(doctype, name, "docstatus") == 2:
		_drop_reversed_ledgers(doctype, name)
	frappe.delete_doc(doctype, name)


def _unlink_between(docs):
	"""Clear the links the documents hold to one another, so cross-linked documents (a survey and its openings) can go in any order."""
	inside = {(d["doctype"], d["name"]) for d in docs}
	for d in docs:
		if not d["doctype"].startswith("NXG "):
			continue  # thinkNXG ERP documents keep their links: their own cancel logic reads them
		meta = frappe.get_meta(d["doctype"])
		for df in meta.get("fields", {"fieldtype": "Link"}):
			if df.options and df.fieldname != "amended_from" and (df.options, frappe.db.get_value(d["doctype"], d["name"], df.fieldname)) in inside:
				frappe.db.set_value(d["doctype"], d["name"], df.fieldname, None, update_modified=False)
		for tf in meta.get("fields", {"fieldtype": ["in", ["Table", "Table MultiSelect"]]}):
			for cf in frappe.get_meta(tf.options).get("fields", {"fieldtype": "Link"}):
				for row in frappe.get_all(tf.options, filters={"parent": d["name"], "parenttype": d["doctype"]}, fields=["name", cf.fieldname]):
					if (cf.options, row.get(cf.fieldname)) in inside:
						frappe.db.set_value(tf.options, row.name, cf.fieldname, None, update_modified=False)


@frappe.whitelist()
def delete_enquiry_with_linked(enquiry):
	"""Delete an enquiry with every document that depends on it (openings, surveys, configurations, estimates, quotations).

	thinkNXG's own "Delete All" stops at the first submitted document. This cancels submitted ones in dependency order and then deletes
	them. It is all or nothing: if thinkNXG ERP refuses a document (for example a payment that cannot be cancelled), nothing is changed."""
	frappe.only_for(ALLOWED)
	if not frappe.db.exists("NXG Enquiry", enquiry):
		frappe.throw(_("Enquiry {0} was not found").format(enquiry))
	docs, truncated = collect_deletion_blockers("NXG Enquiry", enquiry)
	if truncated:
		frappe.throw(_("Enquiry {0} has too many linked documents to delete at once").format(enquiry))
	todo = [*docs, frappe._dict(doctype="NXG Enquiry", name=enquiry)]
	# The completed-work guards on the NXG documents (a finished inspection, a dispatched note, a started job...) protect against deleting
	# one by mistake. This action is the deliberate way to remove a whole enquiry, so they are lifted for its duration only.
	frappe.flags.nxg_cascade_delete = True
	try:
		_unlink_between(todo)
		process_linked_docs_in_dependency_order(todo, _cancel_then_delete)
	except Exception:
		frappe.db.rollback()
		raise
	finally:
		frappe.flags.nxg_cascade_delete = False
	return {"deleted": len(todo)}
