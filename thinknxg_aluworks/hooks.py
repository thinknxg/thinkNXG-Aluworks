app_name = "thinknxg_aluworks"
app_title = "thinkNXG Aluworks"
app_publisher = "Kreatao"
app_description = "Windows, Doors, Facades & Manufacturing Management System"
app_email = "sales@kreatao.com"
app_license = "MIT"
app_icon = "fa fa-th-large"
app_color = "#FF0000"
app_logo_url = "/assets/thinknxg_aluworks/images/thinknxg-aluworks-logo.svg"
app_home = "/desk/thinknxg-aluworks"
source_link = "https://github.com/thinknxg/thinkNXG-Aluworks"

required_apps = ["frappe/erpnext"]

add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/thinknxg_aluworks/images/thinknxg-aluworks-mark.svg",
		"title": app_title,
		"route": app_home,
		"has_permission": "thinknxg_aluworks.utils.permissions.check_app_permission",
	}
]

app_include_css = "/assets/thinknxg_aluworks/css/thinknxg_aluworks.css"
app_include_js = ["/assets/thinknxg_aluworks/js/thinknxg_aluworks.js", "/assets/thinknxg_aluworks/js/thinknxg_brand.js"]

# Roles must exist BEFORE doctypes are synced (doctype permissions reference them).
before_install = "thinknxg_aluworks.install.before_install"
after_install = "thinknxg_aluworks.install.after_install"
after_migrate = "thinknxg_aluworks.install.after_migrate"

doctype_js = {"Lead": "public/js/lead.js", "Sales Order": "public/js/sales_order.js", "Sales Invoice": "public/js/sales_invoice.js"}

scheduler_events = {
	"daily": [
		"thinknxg_aluworks.aluworks_crm.reminders.send_followup_reminders",
		"thinknxg_aluworks.quotation.expiry.expire_quotations",
		"thinknxg_aluworks.procurement.service.refresh_planned",
		"thinknxg_aluworks.aftersales.service.expire_warranties",
		"thinknxg_aluworks.budget.service.refresh_all",
	],
}

doc_events = {
	"Lead": {"on_update": "thinknxg_aluworks.prospecting.service.lead_saved"},
	"Sales Invoice": {"on_cancel": "thinknxg_aluworks.einvoice.service.invoice_cancelled"},
	"Sales Order": {"on_cancel": [
		"thinknxg_aluworks.procurement.service.sales_order_cancelled",
		"thinknxg_aluworks.production.service.sales_order_cancelled",
	]},
	"NXG Product Configuration": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Estimate": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Quotation": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Project BOQ": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Project Budget": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Project Revision": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG BOQ Revision Request": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"NXG Budget Revision Request": {
		"validate": "thinknxg_aluworks.workflows.events.before_save",
		"on_update": "thinknxg_aluworks.workflows.events.after_save",
	},
	"Material Request": {
		"validate": "thinknxg_aluworks.boq.service.validate_material_request",
		"on_update": "thinknxg_aluworks.boq.service.material_request_changed",
		"on_submit": "thinknxg_aluworks.boq.service.material_request_changed",
		"on_cancel": "thinknxg_aluworks.boq.service.material_request_changed",
		"after_delete": "thinknxg_aluworks.boq.service.material_request_changed",
	},
	"Purchase Order": {
		"before_submit": "thinknxg_aluworks.budget.service.check_purchase_order",
		"on_submit": [
			"thinknxg_aluworks.boq.service.purchase_order_changed",
			"thinknxg_aluworks.budget.service.documents_changed",
		],
		"on_cancel": [
			"thinknxg_aluworks.boq.service.purchase_order_changed",
			"thinknxg_aluworks.budget.service.documents_changed",
		],
	},
	"Purchase Receipt": {
		"on_submit": [
			"thinknxg_aluworks.boq.service.purchase_receipt_changed",
			"thinknxg_aluworks.budget.service.documents_changed",
		],
		"on_cancel": [
			"thinknxg_aluworks.boq.service.purchase_receipt_changed",
			"thinknxg_aluworks.budget.service.documents_changed",
		],
	},
	"Purchase Invoice": {
		"on_submit": "thinknxg_aluworks.budget.service.documents_changed",
		"on_cancel": "thinknxg_aluworks.budget.service.documents_changed",
	},
	"Journal Entry": {
		"on_submit": "thinknxg_aluworks.budget.service.documents_changed",
		"on_cancel": "thinknxg_aluworks.budget.service.documents_changed",
	},
	"Stock Entry": {
		"on_submit": "thinknxg_aluworks.production.service.stock_entry_submitted",
		"on_cancel": "thinknxg_aluworks.production.service.stock_entry_cancelled",
	},
}

export_python_type_annotations = True


# Branding (see setup/branding.py and public/js/thinknxg_brand.js)
boot_session = "thinknxg_aluworks.setup.branding.boot_session"
website_context = {"favicon": "/assets/thinknxg_aluworks/images/thinknxg-aluworks-mark.svg", "splash_image": "/assets/thinknxg_aluworks/images/thinknxg-aluworks-logo.svg"}
_ev = doc_events.setdefault("Email Queue", {})
_ev["before_insert"] = list(_ev.get("before_insert") or []) + ["thinknxg_aluworks.setup.branding.rebrand_email_footer"]


# thinkNXG ERP documents carry the Aluworks links of what they were made from
for _dt in ("Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"):
	_ev = doc_events.setdefault(_dt, {})
	_cur = _ev.get("validate") or []
	if isinstance(_cur, str):
		_cur = [_cur]
	_ev["validate"] = list(_cur) + ["thinknxg_aluworks.utils.doclinks.inherit"]
for _dt in ("Quotation", "Sales Order"):
	_ev = doc_events.setdefault(_dt, {})
	_cur = _ev.get("validate") or []
	if isinstance(_cur, str):
		_cur = [_cur]
	_ev["validate"] = list(_cur) + ["thinknxg_aluworks.utils.doclinks.estimate_of"]
_ev = doc_events.setdefault("Work Order", {})
_ev["validate"] = list(_ev.get("validate") or []) + ["thinknxg_aluworks.utils.doclinks.work_order_links"]

# Connections panel of thinkNXG ERP documents (see dashboards.py)
override_doctype_dashboards = {'Customer': ['thinknxg_aluworks.dashboards.customer'], 'Delivery Note': ['thinknxg_aluworks.dashboards.delivery_note'], 'Lead': ['thinknxg_aluworks.dashboards.lead'], 'Material Request': ['thinknxg_aluworks.dashboards.material_request'], 'Project': ['thinknxg_aluworks.dashboards.project'], 'Purchase Invoice': ['thinknxg_aluworks.dashboards.purchase_invoice'], 'Purchase Order': ['thinknxg_aluworks.dashboards.purchase_order'], 'Purchase Receipt': ['thinknxg_aluworks.dashboards.purchase_receipt'], 'Quotation': ['thinknxg_aluworks.dashboards.quotation'], 'Request for Quotation': ['thinknxg_aluworks.dashboards.request_for_quotation'], 'Sales Invoice': ['thinknxg_aluworks.dashboards.sales_invoice'], 'Sales Order': ['thinknxg_aluworks.dashboards.sales_order'], 'Stock Entry': ['thinknxg_aluworks.dashboards.stock_entry'], 'Supplier Quotation': ['thinknxg_aluworks.dashboards.supplier_quotation'], 'Work Order': ['thinknxg_aluworks.dashboards.work_order']}


# Project Revision: every posting or planning document keeps its revision on its own project and uses only an approved one
for _dt in ("Material Request", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Stock Entry", "Sales Order",
			"Sales Invoice", "Delivery Note", "Journal Entry", "Payment Entry", "NXG Project BOQ", "NXG Project Budget"):
	_ev = doc_events.setdefault(_dt, {})
	_cur = _ev.get("before_validate") or []
	if isinstance(_cur, str):
		_cur = [_cur]
	_ev["before_validate"] = ["thinknxg_aluworks.revision.service.apply_project_revision"] + list(_cur)
