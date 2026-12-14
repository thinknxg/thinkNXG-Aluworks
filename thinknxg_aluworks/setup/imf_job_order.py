"""Fields used by the IMF Job Order print format."""
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def create_imf_job_order_fields():
	fields, after = [], "items"
	for name, label, fieldtype in (
		("imf_jo_section", "Job Order Details", "Section Break"),
		("imf_project_no", "Project No", "Data"),
		("imf_project_name", "Project Name (print)", "Data"),
		("imf_consultant", "Consultant", "Data"),
		("imf_duration", "Project Duration", "Data"),
		("imf_jo_column", "", "Column Break"),
		("imf_location", "Project Location", "Data"),
		("imf_ref", "Our Ref (Quotation No)", "Data"),
		("imf_loi", "L.O.I", "Data"),
		("imf_execution", "Execution", "Select"),
	):
		field = dict(fieldname=name, label=label, fieldtype=fieldtype, insert_after=after, allow_on_submit=1)
		if fieldtype == "Select":
			field["options"] = "\nIn House\nSub Contract"
		fields.append(field)
		after = name
	create_custom_fields({"Sales Order": fields})
