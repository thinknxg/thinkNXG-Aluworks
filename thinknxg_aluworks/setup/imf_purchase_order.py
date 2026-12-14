"""Fields used by the IMF Purchase Order print format."""
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def create_imf_purchase_order_fields():
	def f(name, label, after, fieldtype="Data", **kw):
		return dict(fieldname=name, label=label, fieldtype=fieldtype, insert_after=after, allow_on_submit=1, **kw)

	create_custom_fields({
		"Purchase Order": [
			f("imf_po_section", "Print Details", "items", "Section Break"),
			f("imf_ref", "Order No (print)", "imf_po_section", no_copy=1),
			f("imf_po_ref", "Ref", "imf_ref"),
			f("imf_po_attn", "Attn", "imf_po_ref"),
		],
		"Purchase Order Item": [f("imf_size", "Size", "uom", in_list_view=1, columns=1)],
	})
