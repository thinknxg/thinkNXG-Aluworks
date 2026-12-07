"""Dimension limit checks shared by the configurator, survey and estimation (Phase 2-4)."""


def _flt(value):
	try:
		return float(value or 0)
	except (TypeError, ValueError):
		return 0.0


def dimension_violations(width_mm, height_mm, limits):
	"""Return human-readable violations of a series' min/max width/height (0 = no limit)."""
	errors = []
	for label, value, lo_key, hi_key in (
		("Width", width_mm, "min_width_mm", "max_width_mm"),
		("Height", height_mm, "min_height_mm", "max_height_mm"),
	):
		value = _flt(value)
		if value <= 0:
			errors.append(f"{label} must be greater than zero")
			continue
		lo, hi = _flt(limits.get(lo_key)), _flt(limits.get(hi_key))
		if lo and value < lo:
			errors.append(f"{label} {value:g} mm is below the series minimum of {lo:g} mm")
		if hi and value > hi:
			errors.append(f"{label} {value:g} mm exceeds the series maximum of {hi:g} mm")
	return errors
