"""Framework-free site survey logic: unit normalisation, row validation, opening keys, schedules."""

import re

from thinknxg_aluworks.utils.limits import dimension_violations
from thinknxg_aluworks.utils.units import UnitError, to_mm

MM2_PER_SQM = 1_000_000.0


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def _norm(text):
	return re.sub(r"\s+", " ", str(text or "").strip()).lower()


def row_derived(row):
	"""Width/height in mm from the entered unit, and the area of ONE opening in m2."""
	unit = row.get("unit") or "mm"
	w, h = to_mm(row.get("width"), unit), to_mm(row.get("height"), unit)
	return {"width_mm": w, "height_mm": h, "area_sqm": round(w * h / MM2_PER_SQM, 3)}


def row_errors(row, idx):
	p = f"Row {idx}"
	errors = []
	if not str(row.get("floor") or "").strip():
		errors.append(f"{p}: Floor is required")
	if not str(row.get("opening_ref") or "").strip():
		errors.append(f"{p}: Opening reference is required")
	try:
		derived = row_derived(row)
	except UnitError as exc:
		return errors + [f"{p}: {exc}"]
	if derived["width_mm"] <= 0:
		errors.append(f"{p}: Width must be greater than zero")
	if derived["height_mm"] <= 0:
		errors.append(f"{p}: Height must be greater than zero")
	if _flt(row.get("quantity")) < 1:
		errors.append(f"{p}: Quantity must be at least 1")
	if _flt(row.get("wall_thickness_mm")) < 0:
		errors.append(f"{p}: Wall thickness cannot be negative")
	sill, lintel = _flt(row.get("sill_level_mm")), _flt(row.get("lintel_level_mm"))
	# A lintel of 0 means "not recorded"; a sill of 0 is a valid floor-level sill.
	if lintel and lintel <= sill:
		errors.append(f"{p}: Lintel level must be above the sill level")
	return errors


def opening_key(enquiry, row):
	"""Stable identity of an opening across survey revisions (case/space-insensitive)."""
	return "|".join(_norm(x) for x in (enquiry, row.get("building"), row.get("floor"), row.get("room"), row.get("opening_ref")))


def duplicate_openings(enquiry, rows):
	seen, dups = {}, []
	for i, row in enumerate(rows, 1):
		key = opening_key(enquiry, row)
		if key in seen:
			dups.append((seen[key], i))
		else:
			seen[key] = i
	return dups


def survey_errors(doc):
	rows = doc.get("measurements") or []
	errors = []
	if not rows:
		errors.append("Add at least one measured opening")
	for i, row in enumerate(rows, 1):
		errors.extend(row_errors(row, i))
	for first, again in duplicate_openings(doc.get("enquiry"), rows):
		errors.append(f"Row {again}: duplicates opening in row {first} (same building, floor, room and opening)")
	if doc.get("customer_approval"):
		if not str(doc.get("customer_approved_by") or "").strip():
			errors.append("Approved By is required when the customer has approved the measurements")
		if not doc.get("customer_approval_date"):
			errors.append("Approval Date is required when the customer has approved the measurements")
	return errors


def series_warnings(row, limits):
	"""Soft warnings (not errors): measured size outside the chosen series' limits."""
	if not limits:
		return []
	d = row_derived(row)
	return dimension_violations(d["width_mm"], d["height_mm"], limits)


def totals(rows):
	qty = sum(int(_flt(r.get("quantity"))) for r in rows)
	area = sum(row_derived(r)["area_sqm"] * _flt(r.get("quantity")) for r in rows)
	return {"total_openings": qty, "total_area_sqm": round(area, 2)}


def floor_sort_key(floor):
	"""Basements first (B2, B1), then Ground, then numbered floors, Mezzanine, then Roof/Terrace last."""
	t = str(floor or "").strip().lower()
	m = re.match(r"^(?:basement\s*|b)(\d*)$", t)
	if m:
		return (0, -int(m.group(1) or 1), t)
	if t in ("g", "gf", "ground", "ground floor"):
		return (1, 0, t)
	m = re.match(r"^(\d+)(?:st|nd|rd|th)?(?:\s*floor)?$", t) or re.match(r"^(?:f|l|level\s*|floor\s*)(\d+)$", t)
	if m:
		return (2, int(m.group(1)), t)
	if t.startswith("mezz"):
		return (2, 0, t)
	if t in ("roof", "terrace", "roof top", "rooftop"):
		return (4, 0, t)
	return (3, 0, t)


def floor_summary(rows):
	"""Floor-wise schedule: openings (qty), distinct opening lines and area, ordered bottom to top."""
	floors = {}
	for row in rows:
		f = str(row.get("floor") or "").strip() or "Not Set"
		b = floors.setdefault(f, {"floor": f, "lines": 0, "openings": 0, "area_sqm": 0.0})
		qty = _flt(row.get("quantity"))
		b["lines"] += 1
		b["openings"] += int(qty)
		b["area_sqm"] += _flt(row.get("area_sqm")) * qty
	out = sorted(floors.values(), key=lambda b: floor_sort_key(b["floor"]))
	for b in out:
		b["area_sqm"] = round(b["area_sqm"], 2)
	return out
