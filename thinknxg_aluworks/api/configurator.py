import json

import frappe
from frappe import _

from thinknxg_aluworks.calculators.service import run_configuration
from thinknxg_aluworks.utils import editor as drawing
from thinknxg_aluworks.utils.elevation import elevation_svg
from thinknxg_aluworks.utils.layout import geometry, template_errors

APPROVER_ROLES = ("Design Engineer", "Estimation Engineer", "thinkNXG Administrator", "System Manager")
BULK_SYNC_LIMIT = 50


def _preview(data):
	data["divisions"] = [d for d in data.get("divisions") or [] if d.get("axis") and d.get("index")]
	data["panel_overrides"] = [o for o in data.get("panel_overrides") or [] if o.get("panel_type")]
	result = run_configuration(data)
	result["svg"] = elevation_svg(result["geometry"], data.get("title") or "") if result["geometry"] else ""
	result["editor"] = drawing.limits()
	return result


@frappe.whitelist()
def preview_configuration(doc):
	"""Live preview of an unsaved configuration form: components, errors, warnings, the SVG elevation and its geometry."""
	frappe.has_permission("NXG Product Configuration", "read", throw=True)
	data = frappe.parse_json(doc) if isinstance(doc, str) else doc
	return _preview(data)


@frappe.whitelist()
def editor_config_edit(doc, op):
	"""Apply one drawing edit (drag a divider, drop a panel type, reset) to an unsaved configuration form.

	Nothing is saved: the form keeps the returned panel sizes and panel type changes and saves them with the document.
	"""
	frappe.has_permission("NXG Product Configuration", "read", throw=True)
	data = frappe.parse_json(doc) if isinstance(doc, str) else doc
	op = frappe.parse_json(op) if isinstance(op, str) else op
	if data.get("status") in ("Approved", "Superseded"):
		return {"errors": [_("An approved configuration is locked. Create a new version to change the drawing.")]}
	name = data.get("layout_template")
	if not (name and frappe.db.exists("NXG Layout Template", name)):
		return {"errors": [_("Choose a layout template first")]}
	layout = frappe.get_cached_doc("NXG Layout Template", name).as_dict()
	out = drawing.apply_config_edit(data, layout, op)
	if out["errors"]:
		return {"errors": out["errors"]}
	data["divisions"], data["panel_overrides"] = out["divisions"], out["panel_overrides"]
	return {"errors": [], "divisions": out["divisions"], "panel_overrides": out["panel_overrides"], "preview": _preview(data)}


def _layout_preview(data):
	out = {"errors": template_errors(data), "svg": "", "geometry": None, "editor": drawing.limits()}
	if out["errors"]:
		return out
	geo, errors = geometry(1200, 1200, data)
	out["errors"] = errors
	if geo:
		out["geometry"], out["svg"] = geo, elevation_svg(geo, data.get("template_name") or "")
	return out


@frappe.whitelist()
def preview_layout(doc):
	"""Live nominal 1200 x 1200 mm drawing of an unsaved Layout Template form."""
	frappe.has_permission("NXG Layout Template", "read", throw=True)
	data = frappe.parse_json(doc) if isinstance(doc, str) else doc
	return _layout_preview(data)


@frappe.whitelist()
def editor_template_edit(doc, op):
	"""Apply one drawing edit (set a cell's panel type, add or remove a column or row) to an unsaved Layout Template form."""
	frappe.has_permission("NXG Layout Template", "read", throw=True)
	data = dict(frappe.parse_json(doc) if isinstance(doc, str) else doc)
	op = frappe.parse_json(op) if isinstance(op, str) else op
	out = drawing.apply_template_edit(data, op)
	if out["errors"]:
		return {"errors": out["errors"]}
	data.update(columns=out["columns"], rows=out["rows"], panels=out["panels"])
	return {"errors": [], "columns": out["columns"], "rows": out["rows"], "panels": out["panels"], "preview": _layout_preview(data)}


@frappe.whitelist()
def get_elevation_svg(configuration):
	doc = frappe.get_doc("NXG Product Configuration", configuration)
	doc.check_permission("read")
	return elevation_svg(json.loads(doc.geometry_json), doc.title or "") if doc.geometry_json else ""


@frappe.whitelist()
def get_layout_svg(template):
	"""Nominal 1200 x 1200 mm drawing of a Layout Template, for the template form."""
	frappe.has_permission("NXG Layout Template", "read", template, throw=True)
	layout = frappe.get_cached_doc("NXG Layout Template", template).as_dict()
	geo, errors = geometry(1200, 1200, layout)
	return elevation_svg(geo, template) if geo else ""


@frappe.whitelist()
def approve_configuration(configuration):
	frappe.only_for(APPROVER_ROLES)
	doc = frappe.get_doc("NXG Product Configuration", configuration)
	doc.check_permission("write")
	doc.approve()
	return doc.status


@frappe.whitelist()
def new_version(configuration):
	"""An unsaved copy of a configuration (any status) as the next draft version."""
	source = frappe.get_doc("NXG Product Configuration", configuration)
	source.check_permission("read")
	frappe.has_permission("NXG Product Configuration", "create", throw=True)
	doc = frappe.copy_doc(source)
	doc.status = "Draft"
	doc.version = None
	doc.approved_by = doc.approved_on = None
	doc.set("components", [])
	return doc


@frappe.whitelist()
def create_configurations(enquiry, product_system, product_series, layout_template, colour_finish=None, glass_specification=None):
	"""Draft one configuration per active opening of the enquiry that has none yet."""
	frappe.has_permission("NXG Product Configuration", "create", throw=True)
	frappe.has_permission("NXG Enquiry", "read", enquiry, throw=True)
	args = dict(
		enquiry=enquiry, product_system=product_system, product_series=product_series, layout_template=layout_template,
		colour_finish=colour_finish, glass_specification=glass_specification,
	)
	openings = frappe.get_all("NXG Project Opening", {"enquiry": enquiry, "status": "Active"}, pluck="name")
	if len(openings) > BULK_SYNC_LIMIT:
		frappe.enqueue("thinknxg_aluworks.api.configurator._bulk_job", queue="long", user=frappe.session.user, openings=openings, **args)
		return {"queued": True, "openings": len(openings)}
	return _bulk(openings, **args)


def _bulk(openings, **args):
	created, skipped = [], []
	for name in openings:
		if frappe.db.exists("NXG Product Configuration", {"project_opening": name, "status": ["!=", "Superseded"]}):
			skipped.append({"opening": name, "reason": _("Already has a configuration")})
			continue
		doc = frappe.new_doc("NXG Product Configuration")
		doc.update({k: v for k, v in args.items() if k != "enquiry"})
		doc.project_opening = name
		try:
			doc.insert()
			created.append(doc.name)
		except frappe.ValidationError as exc:
			skipped.append({"opening": name, "reason": frappe.utils.strip_html(str(exc))[:300]})
	return {"queued": False, "created": created, "skipped": skipped}


def _bulk_job(user, openings, **args):
	frappe.set_user(user)
	out = _bulk(openings, **args)
	frappe.publish_realtime(
		"msgprint", _("Configurations: {0} created, {1} skipped").format(len(out["created"]), len(out["skipped"])), user=user
	)
