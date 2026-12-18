"""Database-backed entry point for the configurator: loads masters, then calls the pure pipeline."""

import frappe

from thinknxg_aluworks.calculators.pipeline import input_errors, run

PROFILE_FIELDS = [
	"name", "profile_code", "profile_role", "product_series", "colour_finish", "item", "disabled",
	"reinforcement_required", "reinforcement_profile", "weight_per_metre_kg", "standard_length_mm",
]
HARDWARE_FIELDS = ["name", "hardware_code", "hardware_type", "material_technology", "colour_finish", "item", "disabled", "max_sash_weight_kg"]
LIMIT_FIELDS = [
	"product_system", "min_width_mm", "max_width_mm", "min_height_mm", "max_height_mm", "max_sash_weight_kg",
	"min_glass_thickness_mm", "max_glass_thickness_mm",
]


def _empty(errors):
	return {"components": [], "geometry": None, "errors": errors, "warnings": [], "unresolved": 0, "summary": {}}


def run_configuration(cfg):
	"""`cfg` is a plain dict (a saved document or an unsaved form). Never raises for user mistakes."""
	errors = input_errors(cfg)
	if errors:
		return _empty(errors)
	system = frappe.db.get_value("NXG Product System", cfg["product_system"], ["name", "material_technology", "thermal_break"], as_dict=True)
	series = frappe.db.get_value("NXG Product Series", cfg["product_series"], LIMIT_FIELDS, as_dict=True)
	if not system or not series:
		return _empty(["Product System or Product Series was not found"])
	if not frappe.db.exists("NXG Layout Template", cfg["layout_template"]):
		return _empty([f"Layout Template {cfg['layout_template']} was not found"])
	layout = frappe.get_cached_doc("NXG Layout Template", cfg["layout_template"]).as_dict()
	rule_names = frappe.get_all("NXG Calculation Rule", filters={"product_system": cfg["product_system"], "disabled": 0}, pluck="name")
	rules = [frappe.get_cached_doc("NXG Calculation Rule", n).as_dict() for n in rule_names]
	profiles = frappe.get_all("NXG Profile Master", filters={"product_series": cfg["product_series"], "disabled": 0}, fields=PROFILE_FIELDS, limit_page_length=0)
	wanted = {p.reinforcement_profile for p in profiles if p.reinforcement_profile}
	extra = frappe.get_all("NXG Profile Master", filters={"name": ["in", list(wanted)]}, fields=PROFILE_FIELDS) if wanted else []
	by_name = {p["name"]: p for p in list(profiles) + list(extra)}
	hardware = frappe.get_all(
		"NXG Hardware Master",
		filters={"disabled": 0, "material_technology": ["in", ["All", system.material_technology]]},
		fields=HARDWARE_FIELDS, limit_page_length=0,
	)
	glass = None
	if cfg.get("glass_specification"):
		glass = frappe.db.get_value("NXG Glass Specification", cfg["glass_specification"], ["name", "item", "weight_kg_per_sqm", "thickness_mm"], as_dict=True)
	catalog = {
		"system": dict(system), "limits": dict(series), "profiles": [dict(p) for p in profiles], "hardware": [dict(h) for h in hardware],
		"profiles_by_name": {k: dict(v) for k, v in by_name.items()}, "glass": dict(glass) if glass else None,
	}
	result = run(cfg, layout, rules, catalog)
	if result["components"]:
		from thinknxg_aluworks.estimation.service import attach_finish_rates

		attach_finish_rates(result["components"], cfg)
	return result
