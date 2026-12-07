"""uPVC engine: adds steel reinforcement for every resolved profile that requires it.

Reinforcement length = profile length - 2 x `reinforcement_deduction_mm` (a constant on the rule; default 0).
Weld allowances belong in the rule's length formula (for example `W + 2 * weld_loss`).
"""


def post_process(components, ctx):
	catalog, warnings, extra = ctx["catalog"], [], []
	by_name = catalog.get("profiles_by_name", {})
	for c in components:
		if c["component_kind"] != "Profile" or not c.get("resolved") or c.get("profile_role") == "Reinforcement":
			continue
		profile = by_name.get(c["profile"]) or {}
		if not profile.get("reinforcement_required"):
			continue
		deduction = float((c.get("_constants") or {}).get("reinforcement_deduction_mm", 0) or 0)
		steel = by_name.get(profile.get("reinforcement_profile"))
		extra.append(
			{
				"element": c["element"], "panel_no": c["panel_no"], "panel_type": c["panel_type"], "component_kind": "Profile",
				"profile_role": "Reinforcement", "description": f"Steel reinforcement for {profile.get('profile_code')}",
				"profile": (steel or {}).get("name"), "hardware": None, "item": (steel or {}).get("item"), "qty": c["qty"],
				"length_mm": round(max((c["length_mm"] or 0) - 2 * deduction, 0), 3), "width_mm": None, "height_mm": None,
				"area_sqm": None, "cut_angle": "90", "resolved": 1 if steel else 0,
				"note": "" if steel else "Reinforcement profile is not in the catalogue",
			}
		)
	return components + extra, warnings
