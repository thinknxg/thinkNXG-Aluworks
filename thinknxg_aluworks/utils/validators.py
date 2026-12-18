"""Framework-free validation and derived-value logic for the Phase 1 masters.

Controllers call these with `doc.as_dict()`; each returns plain-English messages (the controller translates
and raises one frappe.ValidationError) so the rules can be unit-tested without a thinkNXG site.
"""

from thinknxg_aluworks.utils.glass import (
	GLASS_KG_PER_SQM_PER_MM,
	IGU_TYPES,
	GlassCompositionError,
	parse_composition,
)


def flt(value, default=0.0):
	try:
		return float(value) if value not in (None, "") else default
	except (TypeError, ValueError):
		return default


# ---- settings -----------------------------------------------------------------------------
def settings_errors(v):
	errors = []
	for field, label in (
		("default_kerf_mm", "Saw Kerf"),
		("default_end_trim_mm", "End Trim"),
		("reusable_offcut_min_mm", "Reusable Offcut Threshold"),
	):
		if flt(v.get(field)) < 0:
			errors.append(f"{label} cannot be negative")
	for field, label in (
		("default_wastage_aluminium", "Aluminium wastage"),
		("default_wastage_upvc", "uPVC wastage"),
		("default_wastage_wood", "Wood wastage"),
	):
		if not 0 <= flt(v.get(field)) < 100:
			errors.append(f"{label} must be between 0 and 100 percent")
	return errors


# ---- product system -----------------------------------------------------------------------
def product_system_errors(v):
	errors = []
	if v.get("thermal_break") and v.get("material_technology") not in (None, "", "Aluminium"):
		errors.append("Thermal Break applies to Aluminium systems only")
	wastage = v.get("default_wastage_percent")
	if wastage not in (None, "") and not 0 <= flt(wastage) < 100:
		errors.append("Default Wastage % must be between 0 and 100")
	return errors


# ---- product series -----------------------------------------------------------------------
def series_errors(v):
	errors = []
	for label, lo, hi in (("Width", "min_width_mm", "max_width_mm"), ("Height", "min_height_mm", "max_height_mm")):
		lo_v, hi_v = flt(v.get(lo)), flt(v.get(hi))
		if hi_v and lo_v > hi_v:
			errors.append(f"Minimum {label.lower()} ({lo_v:g}) is greater than maximum {label.lower()} ({hi_v:g})")
	if flt(v.get("max_glass_thickness_mm")) and flt(v.get("min_glass_thickness_mm")) > flt(v.get("max_glass_thickness_mm")):
		errors.append("Minimum glass thickness is greater than maximum glass thickness")
	return errors


# ---- profile master -----------------------------------------------------------------------
def profile_unique_key(v):
	return "|".join(
		[str(v.get("product_series") or "-"), str(v.get("profile_code") or "").strip(), str(v.get("colour_finish") or "-")]
	).lower()


def profile_errors(v, name=None):
	errors = []
	tech = v.get("material_technology")
	if not str(v.get("profile_code") or "").strip():
		errors.append("Profile Code is required")
	if tech in ("Aluminium", "uPVC") and flt(v.get("weight_per_metre_kg")) <= 0:
		errors.append("Weight per Metre is required for aluminium and uPVC profiles (weight-based estimation depends on it)")
	if flt(v.get("standard_length_mm")) <= 0:
		errors.append("Standard Bar Length must be greater than zero")
	if v.get("reinforcement_required"):
		if tech != "uPVC":
			errors.append("Steel reinforcement applies to uPVC profiles only")
		if not v.get("reinforcement_profile"):
			errors.append("Select the Reinforcement Profile")
		elif name and v.get("reinforcement_profile") == name:
			errors.append("A profile cannot be its own reinforcement")
	if not 0 <= flt(v.get("moisture_content_percent")) <= 100:
		errors.append("Moisture Content must be between 0 and 100 percent")
	if flt(v.get("chambers")) < 0:
		errors.append("Chambers cannot be negative")
	return errors


def profile_derived(v):
	return {
		"weight_per_bar_kg": round(flt(v.get("weight_per_metre_kg")) * flt(v.get("standard_length_mm")) / 1000.0, 3),
		"unique_key": profile_unique_key(v),
	}


# ---- hardware master ----------------------------------------------------------------------
def hardware_unique_key(v):
	return "|".join([str(v.get("hardware_code") or "").strip(), str(v.get("colour_finish") or "-")]).lower()


def hardware_errors(v):
	errors = []
	if not str(v.get("hardware_code") or "").strip():
		errors.append("Hardware Code is required")
	if flt(v.get("max_sash_weight_kg")) < 0:
		errors.append("Rated Sash Weight cannot be negative")
	return errors


def hardware_derived(v):
	return {"unique_key": hardware_unique_key(v)}


# ---- glass specification --------------------------------------------------------------------
def glass_validate(v):
	"""Return (derived_values, errors) for a Glass Specification."""
	errors, derived = [], {}
	glass_type = v.get("glass_type")
	composition = str(v.get("composition") or "").strip()
	thickness = flt(v.get("thickness_mm"))
	panes = int(flt(v.get("pane_count"), 1) or 1)
	pane_thickness = None

	if composition:
		try:
			parsed = parse_composition(composition)
		except GlassCompositionError as exc:
			errors.append(str(exc))
		else:
			thickness, panes, pane_thickness = parsed.total_thickness_mm, parsed.pane_count, parsed.pane_thickness_mm
			derived.update(thickness_mm=thickness, pane_count=panes)
			if parsed.has_toughened:
				derived["is_tempered"] = 1
			if parsed.has_laminated:
				derived["is_laminated"] = 1
	elif glass_type in IGU_TYPES:
		errors.append("Composition is required for insulating glass units, e.g. 6T+12A+6T")
	else:
		pane_thickness = thickness

	if glass_type == "Double Glazing (IGU)" and panes != 2:
		errors.append("Double glazing needs exactly two glass panes")
	if glass_type == "Triple Glazing (IGU)" and panes != 3:
		errors.append("Triple glazing needs exactly three glass panes")
	if glass_type == "Laminated":
		derived["is_laminated"] = 1
	if glass_type == "Toughened":
		derived["is_tempered"] = 1
	if thickness <= 0:
		errors.append("Overall Thickness must be greater than zero")
	if pane_thickness:
		derived["weight_kg_per_sqm"] = round(pane_thickness * GLASS_KG_PER_SQM_PER_MM, 2)
	return derived, errors
