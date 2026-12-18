import json

import frappe
from frappe import _

from thinknxg_aluworks.utils import survey_sheet as S

CHILD = "NXG Site Measurement"


def _columns():
	meta = frappe.get_meta(CHILD)
	return S.export_columns([f.as_dict() for f in meta.fields])


def _rows(value):
	rows = json.loads(value) if isinstance(value, str) else (value or [])
	if not isinstance(rows, list):
		frappe.throw(_("The openings could not be read"))
	return rows


@frappe.whitelist()
def download_openings(rows, fmt="xlsx"):
	"""Send the openings of the form as it stands, saved or not, as an Excel or CSV file."""
	frappe.has_permission("NXG Site Survey", "read", throw=True)
	try:
		name, content = S.export_file(_rows(rows), _columns(), fmt)
	except S.SheetError as exc:
		frappe.throw(_(str(exc)))
	frappe.response["filename"] = name
	frappe.response["filecontent"] = content
	frappe.response["type"] = "download"


@frappe.whitelist()
def preview_openings_upload(filename, content, existing=None, enquiry=None, mode="skip"):
	"""Read an uploaded Excel or CSV file and say what importing it would do. Nothing is saved: the form applies the rows and the
	survey is saved by the user in the usual way."""
	frappe.has_permission("NXG Site Survey", "write", throw=True)
	columns = _columns()
	try:
		table = S.read_table(filename, S.decode_upload(content))
	except S.SheetError as exc:
		return {"file_errors": [str(exc)], "rows": [], "counts": {"new": 0, "update": 0, "skip": 0, "error": 0}, "columns": []}
	exists = {}

	def link_exists(doctype):
		def check(value):
			if (doctype, value) not in exists:
				exists[(doctype, value)] = bool(frappe.db.exists(doctype, value))
			return exists[(doctype, value)]
		return check

	checks = {c["fieldname"]: link_exists(c["options"]) for c in columns if c["fieldtype"] == "Link" and c["options"]}
	series_systems = {}
	if "product_series" in checks:
		header = {S._norm(h) for h in table[0]}
		if header & {"product series", "product_series"}:
			series_systems = {r.name: r.product_system for r in frappe.get_all("NXG Product Series", fields=["name", "product_system"])}
	result = S.analyse(table, columns, _rows(existing), enquiry, mode, checks, series_systems)
	result["columns"] = [{"fieldname": c["fieldname"], "label": c["label"]} for c in columns]
	return result
