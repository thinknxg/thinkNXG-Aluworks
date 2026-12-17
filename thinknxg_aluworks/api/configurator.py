import json

import frappe
from frappe import _

from thinknxg_aluworks.calculators.service import run_configuration
from thinknxg_aluworks.utils import editor as drawing
from thinknxg_aluworks.utils.elevation import elevation_svg
from thinknxg_aluworks.utils.layout import geometry, template_errors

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
def new_version(configuration):
	"""An unsaved copy of a configuration (any status) as the next draft version."""
	source = frappe.get_doc("NXG Product Configuration", configuration)
	source.check_permission("read")
	frappe.has_permission("NXG Product Configuration", "create", throw=True)
	doc = frappe.copy_doc(source)
	doc.status = "Draft"
	doc.version = None
	doc.approved_by = doc.approved_on = None
	doc.set("components", [row for row in doc.components if row.qty_edited or row.is_extra])  # the next save recalculates the rest and puts these quantities and extra components back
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


# ---------------------------------------------------------------- reusable configuration templates
from frappe.utils import cint, flt  # noqa: E402

from thinknxg_aluworks.calculators.pipeline import COMPONENT_KEYS  # noqa: E402

TEMPLATE = "NXG Configuration Template"
TEMPLATE_INPUTS = ("product_system", "product_series", "layout_template", "colour_finish", "glass_specification", "width_mm", "height_mm")


def _rows(rows, keys):
	return [{k: r.get(k) for k in keys} for r in rows or [] if all(r.get(k) not in (None, "", 0) for k in keys)]


def _fill_template(tpl, data, description=None):
	for key in TEMPLATE_INPUTS:
		tpl.set(key, data.get(key))
	tpl.company = data.get("company")
	# quantities typed on the configuration travel with the template (the template's own save keeps them)
	tpl.set("components", [{k: c.get(k) for k in COMPONENT_KEYS + ("calc_qty", "qty_edited", "is_extra")} for c in data.get("components") or []])
	tpl.set("divisions", _rows(data.get("divisions"), ("axis", "index", "size_mm")))
	tpl.set("panel_overrides", _rows(data.get("panel_overrides"), ("row_no", "col_no", "panel_type")))
	if description is not None:
		tpl.description = description
	source = data.get("name")
	tpl.source_configuration = source if source and frappe.db.exists("NXG Product Configuration", source) else None


def _typed_quantities(components):
	"""{(where, what, n): qty} for the stored components whose quantity was typed in (it differs from the one calculated when they were saved).
	`where, what` do not include sizes, so a template loaded at another size keeps its typed quantities."""
	counts, typed = {}, {}
	for c in components:
		if c.get("is_extra"):
			continue
		key = (c.get("element") or "", c.get("panel_no") or 0, c.get("component_kind") or "", c.get("profile_role") or "", c.get("profile") or c.get("hardware") or c.get("item") or "", c.get("description") or "")
		counts[key] = counts.get(key, 0) + 1
		if c.get("calc_qty") is not None and abs(flt(c.get("qty")) - flt(c.get("calc_qty"))) > 1e-6:
			typed[(key, counts[key])] = flt(c.get("qty"))
	return typed


def _apply_typed_quantities(components, typed):
	"""Put a template's typed quantities on freshly calculated components (dicts); every component remembers its calculated quantity."""
	typed, counts = dict(typed), {}
	for c in components:
		key = (c.get("element") or "", c.get("panel_no") or 0, c.get("component_kind") or "", c.get("profile_role") or "", c.get("profile") or c.get("hardware") or c.get("item") or "", c.get("description") or "")
		counts[key] = counts.get(key, 0) + 1
		c["calc_qty"], c["qty_edited"] = c.get("qty"), 0
		if (key, counts[key]) in typed:
			c["qty"], c["qty_edited"] = typed[(key, counts[key])], 1
	return components


def _signature(components):
	return sorted(
		(c.get("element") or "", c.get("panel_no") or 0, c.get("profile") or c.get("hardware") or c.get("item") or "", round(flt(c.get("qty")), 3),
		 round(flt(c.get("length_mm")), 1), round(flt(c.get("width_mm")), 1), round(flt(c.get("height_mm")), 1))
		for c in components
	)


@frappe.whitelist()
def save_template(doc, template_name, description=None, update=0):
	"""Save a configuration form as a reusable template (`update=1` replaces an existing one). The configuration is checked first."""
	data = frappe.parse_json(doc) if isinstance(doc, str) else doc
	name = (template_name or "").strip()
	if not name:
		frappe.throw(_("Give the template a name"))
	exists = frappe.db.exists(TEMPLATE, name)
	if cint(update):
		if not exists:
			frappe.throw(_("Template {0} does not exist").format(name))
		tpl = frappe.get_doc(TEMPLATE, name)
		tpl.check_permission("write")
	else:
		if exists:
			frappe.throw(_("Template {0} already exists. Choose Update Template to replace it, or use another name.").format(name))
		frappe.has_permission(TEMPLATE, "create", throw=True)
		tpl = frappe.new_doc(TEMPLATE)
		tpl.template_name = name
	_fill_template(tpl, data, description)
	tpl.save() if exists else tpl.insert()
	return tpl.name


@frappe.whitelist()
def get_template(template, project_opening=None):
	"""Everything a form needs to load a template: the inputs, the panel sizes and type changes, and the components calculated now
	(so finish rates and any master changes are current). Nothing is saved and the template is not changed."""
	tpl = frappe.get_doc(TEMPLATE, template)
	tpl.check_permission("read")
	if tpl.disabled:
		frappe.throw(_("Template {0} is disabled").format(template))
	values = {k: tpl.get(k) for k in TEMPLATE_INPUTS}
	divisions = [{"axis": d.axis, "index": d.index, "size_mm": d.size_mm} for d in tpl.divisions]
	overrides = [{"row_no": p.row_no, "col_no": p.col_no, "panel_type": p.panel_type} for p in tpl.panel_overrides]
	company = frappe.db.get_value("NXG Project Opening", project_opening, "company") if project_opening else tpl.company
	result = run_configuration({**values, "company": company, "project_opening": project_opening, "divisions": divisions, "panel_overrides": overrides})
	stored = [c.as_dict() for c in tpl.components if not c.is_extra]
	extras = [c.as_dict() for c in tpl.components if c.is_extra]
	# drift is measured on the calculated quantities: a quantity typed into the template is not a change in the masters
	drift = _signature(result["components"]) != _signature([dict(c, qty=c["calc_qty"] if c.get("calc_qty") is not None else c.get("qty")) for c in stored]) if not result["errors"] else False
	components = _apply_typed_quantities(result["components"], _typed_quantities(stored)) + extras  # extra components added by hand come with the template
	return {
		"values": values, "divisions": divisions, "panel_overrides": overrides, "components": components, "errors": result["errors"],
		"warnings": result["warnings"], "description": tpl.description, "changed_since_saved": drift,
	}


@frappe.whitelist()
def new_configuration_from_template(template, project_opening, width_mm=None, height_mm=None, colour_finish=None, glass_specification=None):
	"""Create a new configuration of an opening from a template. The template is not changed; size, finish and glass can be overridden."""
	frappe.has_permission("NXG Product Configuration", "create", throw=True)
	res = get_template(template, project_opening)
	if res["errors"]:
		frappe.throw("<br>".join(res["errors"]))
	values = dict(res["values"])
	for key, value in (("width_mm", width_mm), ("height_mm", height_mm), ("colour_finish", colour_finish), ("glass_specification", glass_specification)):
		if value not in (None, ""):
			values[key] = value
	doc = frappe.get_doc({"doctype": "NXG Product Configuration", "project_opening": project_opening, "from_template": template, **values,
						  "divisions": res["divisions"], "panel_overrides": res["panel_overrides"],
						  "components": [c for c in res["components"] if c.get("qty_edited") or c.get("is_extra")]})  # the typed quantities and extra components; the rest is calculated
	doc.insert()
	return doc.name


@frappe.whitelist()
def duplicate_template(template, new_name):
	src = frappe.get_doc(TEMPLATE, template)
	src.check_permission("read")
	frappe.has_permission(TEMPLATE, "create", throw=True)
	new_name = (new_name or "").strip()
	if not new_name or frappe.db.exists(TEMPLATE, new_name):
		frappe.throw(_("Choose a new name that is not already used"))
	doc = frappe.copy_doc(src)
	doc.template_name = new_name
	doc.insert()
	return doc.name


@frappe.whitelist()
def rename_template(template, new_name):
	frappe.has_permission(TEMPLATE, "write", template, throw=True)
	new_name = (new_name or "").strip()
	if not new_name or frappe.db.exists(TEMPLATE, new_name):
		frappe.throw(_("Choose a new name that is not already used"))
	return frappe.rename_doc(TEMPLATE, template, new_name)
