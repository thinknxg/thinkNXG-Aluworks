"""Validation of calculation rules and layout masters (framework-free)."""

import re

from thinknxg_aluworks.calculators.pipeline import BASE_VARIABLES
from thinknxg_aluworks.utils.formula import FUNCTION_NAMES, validate
from thinknxg_aluworks.utils.layout import PANEL_TYPES

APPLIES_TO = ("Frame", "Vertical Mullion", "Horizontal Transom", "Any Panel") + PANEL_TYPES
KINDS = ("Profile", "Glass", "Hardware", "Accessory")
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def constant_errors(constants):
	errors, seen = [], set()
	for i, c in enumerate(constants or [], 1):
		name = str(c.get("constant_name") or "").strip()
		if not _IDENT.match(name):
			errors.append(f"Constant {i}: '{name}' is not a valid name (letters, digits, underscore)")
		elif name in BASE_VARIABLES or name in FUNCTION_NAMES:
			errors.append(f"Constant {i}: '{name}' is reserved")
		elif name in seen:
			errors.append(f"Constant {i}: '{name}' is defined twice")
		seen.add(name)
	return errors


def rule_errors(v):
	errors = []
	if v.get("applies_to") not in APPLIES_TO:
		errors.append(f"Applies To must be one of: {', '.join(APPLIES_TO)}")
	errors.extend(constant_errors(v.get("constants")))
	allowed = set(BASE_VARIABLES) | {str(c.get("constant_name")).strip() for c in v.get("constants") or []}
	lines = v.get("lines") or []
	if not lines:
		errors.append("Add at least one rule line")
	for n, line in enumerate(lines, 1):
		p = f"Line {n}"
		kind = line.get("component_kind")
		if kind not in KINDS:
			errors.append(f"{p}: component kind must be one of {', '.join(KINDS)}")
			continue
		if kind == "Profile":
			if not (line.get("profile_role") or line.get("profile_code")):
				errors.append(f"{p}: a Profile line needs a profile role or a profile code")
			if not line.get("length_formula"):
				errors.append(f"{p}: a Profile line needs a length formula")
		if kind == "Hardware" and not (line.get("hardware_type") or line.get("hardware_code")):
			errors.append(f"{p}: a Hardware line needs a hardware type or a hardware code")
		if kind == "Accessory" and not line.get("item"):
			errors.append(f"{p}: an Accessory line needs an Item")
		for field in ("qty_formula", "length_formula", "width_formula", "height_formula", "condition"):
			expr = line.get(field)
			if expr and str(expr).strip():
				errors.extend(f"{p} {field.replace('_', ' ')}: {e}" for e in validate(expr, allowed))
	return errors
