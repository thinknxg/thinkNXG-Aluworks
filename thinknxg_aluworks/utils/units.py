"""Length units. All lengths are stored internally in millimetres (3 decimal places)."""

import math

PRECISION = 3

MM_PER_UNIT = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8}

_ALIASES = {
	"millimeter": "mm", "millimetre": "mm", "millimeters": "mm", "millimetres": "mm",
	"centimeter": "cm", "centimetre": "cm", "centimeters": "cm", "centimetres": "cm",
	"meter": "m", "metre": "m", "meters": "m", "metres": "m",
	"inch": "in", "inches": "in", '"': "in",
	"foot": "ft", "feet": "ft", "'": "ft",
}


class UnitError(ValueError):
	pass


def normalize_unit(unit):
	if unit is None:
		raise UnitError("A length unit is required")
	key = str(unit).strip().lower()
	key = _ALIASES.get(key, key)
	if key not in MM_PER_UNIT:
		raise UnitError(f"Unsupported length unit: {unit!r}. Use one of {', '.join(MM_PER_UNIT)}")
	return key


def _number(value):
	try:
		number = float(value)
	except (TypeError, ValueError):
		raise UnitError(f"Not a number: {value!r}") from None
	if not math.isfinite(number):
		raise UnitError(f"Not a finite number: {value!r}")
	return number


def to_mm(value, unit="mm"):
	return round(_number(value) * MM_PER_UNIT[normalize_unit(unit)], PRECISION)


def from_mm(value_mm, unit="mm"):
	return round(_number(value_mm) / MM_PER_UNIT[normalize_unit(unit)], PRECISION)


def convert(value, from_unit, to_unit):
	"""Convert without intermediate rounding."""
	mm = _number(value) * MM_PER_UNIT[normalize_unit(from_unit)]
	return round(mm / MM_PER_UNIT[normalize_unit(to_unit)], PRECISION)
