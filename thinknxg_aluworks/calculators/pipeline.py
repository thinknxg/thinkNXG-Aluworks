"""Shared configuration pipeline: geometry -> rules -> components. Pure and framework-free.

	run(cfg, layout, rules, catalog) -> {"components", "geometry", "errors", "warnings", "unresolved", "summary"}

The same pipeline serves aluminium, uPVC and wood; only the `post_process` hook of the engine differs
(see calculators/<technology>/engine.py). All sizes are millimetres.
"""

from thinknxg_aluworks.calculators import ENGINES
from thinknxg_aluworks.calculators.resolve import resolve_hardware, resolve_profile
from thinknxg_aluworks.utils.engines import engine_key_for
from thinknxg_aluworks.utils.formula import FormulaError, evaluate, evaluate_condition
from thinknxg_aluworks.utils.layout import NON_OPENING, apply_panel_overrides, geometry
from thinknxg_aluworks.utils.limits import dimension_violations

BASE_VARIABLES = (
	"W", "H", "CW", "CH", "PW", "PH", "FRAME", "MULLION", "COLS", "ROWS", "PANELS", "PANEL_NO", "PANEL_ROW", "PANEL_COL", "LM", "PERIMETER",
)
FRAME, VMULL, HTRANS, ANY_PANEL = "Frame", "Vertical Mullion", "Horizontal Transom", "Any Panel"
COMPONENT_KEYS = (
	"element", "panel_no", "panel_type", "component_kind", "profile_role", "description", "profile", "hardware", "item",
	"qty", "length_mm", "width_mm", "height_mm", "area_sqm", "cut_angle", "resolved", "note",
	"colour_finish", "finish_type", "finish_rate", "finish_basis", "finish_rate_source",
)


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def select_rule(rules, system, series, applies_to):
	"""The rule for (system, applies_to): the series-specific one wins over the system-wide one."""
	wide = None
	for r in rules:
		if r.get("disabled") or r.get("product_system") != system or r.get("applies_to") != applies_to:
			continue
		if r.get("product_series") == series:
			return r
		if not r.get("product_series") and wide is None:
			wide = r
	return wide


def input_errors(cfg):
	errors = []
	for key, label in (("product_system", "Product System"), ("product_series", "Product Series"), ("layout_template", "Layout Template")):
		if not cfg.get(key):
			errors.append(f"{label} is required")
	if _flt(cfg.get("width_mm")) <= 0 or _flt(cfg.get("height_mm")) <= 0:
		errors.append("Width and height must be greater than zero")
	return errors


def _variables(geo, panel=None):
	v = {
		"W": geo["width"], "H": geo["height"], "CW": geo["clear_w"], "CH": geo["clear_h"], "FRAME": geo["frame"],
		"MULLION": geo["mullion"], "COLS": geo["columns"], "ROWS": geo["rows"], "PANELS": len(geo["panels"]),
		"PW": 0.0, "PH": 0.0, "PANEL_NO": 0, "PANEL_ROW": 0, "PANEL_COL": 0,
		# metres for one opening. The estimate multiplies by the number of identical openings, so LM x quantity is the total linear metre.
		"LM": round((geo["width"] + geo["height"]) / 1000.0, 6), "PERIMETER": round(2 * (geo["width"] + geo["height"]) / 1000.0, 6),
	}
	if panel:
		v.update(PW=panel["w"], PH=panel["h"], PANEL_NO=panel["index"], PANEL_ROW=panel["row"], PANEL_COL=panel["col"])
	return v


def _elements(geo):
	yield FRAME, 0, "", [FRAME], None
	if geo["columns"] > 1:
		yield VMULL, 0, "", [VMULL], None
	if geo["rows"] > 1:
		yield HTRANS, 0, "", [HTRANS], None
	for p in geo["panels"]:
		yield f"Panel {p['index']}", p["index"], p["type"], [ANY_PANEL, p["type"]], p


def _constants(rule):
	out = {}
	for c in rule.get("constants") or []:
		out[c.get("constant_name")] = _flt(c.get("value"))
	return out


def run(cfg, layout, rules, catalog):
	result = {"components": [], "geometry": None, "errors": [], "warnings": [], "unresolved": 0, "summary": {}}
	errors, warnings = result["errors"], result["warnings"]
	errors.extend(input_errors(cfg))
	if errors:
		return result
	system = catalog["system"]
	technology = system.get("material_technology")
	series = cfg["product_series"]
	limits = catalog.get("limits") or {}
	if limits.get("product_system") and limits["product_system"] != cfg["product_system"]:
		errors.append(f"Series {series} does not belong to system {cfg['product_system']}")
	if layout.get("applicable_technology") not in (None, "", "All", technology):
		errors.append(f"Layout {layout.get('name')} is for {layout.get('applicable_technology')}, not {technology}")
	errors.extend(dimension_violations(_flt(cfg["width_mm"]), _flt(cfg["height_mm"]), limits))
	layout, override_errors = apply_panel_overrides(layout, cfg.get("panel_overrides"))
	errors.extend(override_errors)
	geo, geo_errors = geometry(cfg["width_mm"], cfg["height_mm"], layout, cfg.get("divisions"))
	errors.extend(geo_errors)
	if errors:
		return result
	result["geometry"] = geo
	finish, glass = cfg.get("colour_finish"), catalog.get("glass")
	comps = []
	# an accessory line whose Item is a rated Hardware Master is checked against the sash weight like a Hardware line
	rated_by_item = {h["item"]: _flt(h.get("max_sash_weight_kg")) for h in catalog.get("hardware") or [] if h.get("item") and _flt(h.get("max_sash_weight_kg"))}

	def add(base, **kw):
		c = {k: None for k in COMPONENT_KEYS}
		c.update(base)
		c.update(kw)
		c["resolved"] = 1 if c.get("resolved", 1) else 0
		comps.append(c)
		return c

	for element, panel_no, ptype, applies, panel in _elements(geo):
		base_vars = _variables(geo, panel)
		for applies_to in applies:
			rule = select_rule(rules, cfg["product_system"], series, applies_to)
			if rule is None:
				continue
			consts = _constants(rule)
			variables = {**base_vars, **consts}
			for n, line in enumerate(rule.get("lines") or [], 1):
				where = f"{rule.get('name') or rule.get('rule_name')} line {n} ({element})"
				try:
					if not evaluate_condition(line.get("condition"), variables):
						continue
					qty = round(evaluate(line.get("qty_formula") or "1", variables), 3)
					if qty <= 0:
						continue
					base = {"element": element, "panel_no": panel_no or None, "panel_type": ptype or None,
							"component_kind": line["component_kind"], "qty": qty, "cut_angle": line.get("cut_angle") or None,
							"_constants": consts}
					kind = line["component_kind"]
					if kind == "Profile":
						length = round(evaluate(line.get("length_formula") or "", variables), 3)
						if length <= 0:
							raise FormulaError("Length must be greater than zero")
						rec, note = resolve_profile(catalog["profiles"], series, line.get("profile_role"), line.get("profile_code"), finish)
						add(base, profile_role=line.get("profile_role") or (rec or {}).get("profile_role"), length_mm=length,
							profile=(rec or {}).get("name"), item=(rec or {}).get("item"), resolved=bool(rec), note=note,
							description=line.get("description") or (f"{rec['profile_code']}" if rec else f"{line.get('profile_role') or line.get('profile_code')} (unresolved)"))
					elif kind == "Glass":
						w = round(evaluate(line.get("width_formula") or "PW", variables), 3)
						h = round(evaluate(line.get("height_formula") or "PH", variables), 3)
						if w <= 0 or h <= 0:
							raise FormulaError("Glass width and height must be greater than zero")
						add(base, width_mm=w, height_mm=h, area_sqm=round(w * h / 1e6, 4), item=(glass or {}).get("item"),
							resolved=bool(glass), note="" if glass else "No glass specification selected",
							description=line.get("description") or (glass or {}).get("name") or "Glass (not selected)")
					elif kind == "Hardware":
						rec, note = resolve_hardware(catalog["hardware"], technology, line.get("hardware_type"), line.get("hardware_code"), finish)
						add(base, hardware=(rec or {}).get("name"), item=(rec or {}).get("item"), resolved=bool(rec), note=note,
							description=line.get("description") or (rec["hardware_code"] if rec else f"{line.get('hardware_type') or line.get('hardware_code')} (unresolved)"))
						comps[-1]["_rated_kg"] = _flt((rec or {}).get("max_sash_weight_kg"))
					elif kind == "Accessory":
						add(base, item=line.get("item"), resolved=bool(line.get("item")), note="" if line.get("item") else "No item set on rule line",
							description=line.get("description") or line.get("item") or "Accessory")
						comps[-1]["_rated_kg"] = rated_by_item.get(line.get("item"), 0.0)
					else:
						raise FormulaError(f"Unknown component kind {kind}")
				except FormulaError as exc:
					errors.append(f"{where}: {exc}")
	if errors:
		return result

	glass_kg = _flt((glass or {}).get("weight_kg_per_sqm"))
	thickness, thin, thick = _flt((glass or {}).get("thickness_mm")), _flt(limits.get("min_glass_thickness_mm")), _flt(limits.get("max_glass_thickness_mm"))
	if thickness and thick and thickness > thick:
		warnings.append(f"Glass {(glass or {}).get('name')} is {thickness:g} mm thick, above the {thick:g} mm this series takes")
	if thickness and thin and thickness < thin:
		warnings.append(f"Glass {(glass or {}).get('name')} is {thickness:g} mm thick, below the {thin:g} mm this series needs")
	max_sash = _flt(limits.get("max_sash_weight_kg"))
	for p in geo["panels"]:
		if p["type"] in NON_OPENING:
			continue
		weight = sum(c["area_sqm"] * c["qty"] for c in comps if c["component_kind"] == "Glass" and c["panel_no"] == p["index"]) * glass_kg
		if max_sash and weight > max_sash:
			warnings.append(f"Panel {p['index']}: glass weighs about {weight:.1f} kg, above the series limit of {max_sash:g} kg")
		for c in comps:
			if c["component_kind"] in ("Hardware", "Accessory") and c["panel_no"] == p["index"] and c.get("_rated_kg") and weight > c["_rated_kg"]:
				warnings.append(f"Panel {p['index']}: glass weighs about {weight:.1f} kg, above the {c['_rated_kg']:g} kg rating of {c['description']}")

	engine = ENGINES[engine_key_for(technology)]
	comps, extra = engine.post_process(comps, {"cfg": cfg, "catalog": catalog, "geometry": geo})
	warnings.extend(extra)
	for c in comps:
		if c.get("note"):
			warnings.append(f"{c['element']}: {c['description']} - {c['note']}")
		c.pop("_constants", None)
		c.pop("_rated_kg", None)
	result["components"] = comps
	result["unresolved"] = sum(1 for c in comps if not c["resolved"])
	result["summary"] = {
		"total_components": len(comps),
		"unresolved_count": result["unresolved"],
		"profile_length_m": round(sum((c["length_mm"] or 0) * c["qty"] for c in comps if c["component_kind"] == "Profile") / 1000.0, 3),
		"glass_area_sqm": round(sum((c["area_sqm"] or 0) * c["qty"] for c in comps if c["component_kind"] == "Glass"), 3),
	}
	return result
