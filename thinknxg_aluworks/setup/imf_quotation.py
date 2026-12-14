"""Fields used by the IMF Quotation print format."""
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def _f(name, label, fieldtype="Data", after=None, **kw):
	return dict(fieldname=name, label=label, fieldtype=fieldtype, insert_after=after, **kw)


def create_imf_quotation_fields():
	create_custom_fields({
		"Quotation": [
			_f("imf_section", "Print Details", "Section Break", "items", collapsible=1),
			_f("imf_ref", "Reference No", after="imf_section", no_copy=1),
			_f("imf_subject", "Subject", after="imf_ref"),
			_f("imf_project", "Project Title (print)", "Small Text", "imf_subject"),
			_f("imf_client", "Client", after="imf_project"),
			_f("imf_consultant", "Consultant", after="imf_client"),
			_f("imf_address", "Address Line (print)", after="imf_consultant"),
			_f("imf_attention", "Attention", after="imf_address"),
			_f("imf_attention_title", "Attention Designation", after="imf_attention"),
			_f("imf_column", "", "Column Break", "imf_attention_title"),
			_f("imf_intro", "Opening Line", "Small Text", "imf_column"),
			_f("imf_material_spec", "Material Specification", "Small Text", "imf_intro"),
			_f("imf_exclusions", "Scope Exclusions (one per line)", "Small Text", "imf_material_spec"),
			_f("imf_signatory", "Signatory", after="imf_exclusions", default="Wilson George"),
			_f("imf_signatory_mobile", "Signatory Mobile", after="imf_signatory", default="050-633 4684"),
		],
		"Quotation Item": [
			_f("imf_type", "Type", after="item_name", in_list_view=1, columns=1),
			_f("imf_width", "Width (mm)", "Data", "imf_type"),
			_f("imf_height", "Height (mm)", "Data", "imf_width"),
		],
	})
