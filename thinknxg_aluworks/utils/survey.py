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
		errors.append(f"{p}: Enter an Opening Series so the opening number can be generated (or type the opening reference)")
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


# The letter(s) a product category contributes to an opening number, for example Window -> W in MW01-W-01.
CATEGORY_CODES = {
	"Window": "W", "Door": "D", "Partition": "P", "Curtain Wall": "CW", "Structural Glazing": "SG", "Shopfront": "SF",
	"Louver": "L", "Railing": "R", "Shower Enclosure": "SE", "Custom Fabrication": "CF",
}


def opening_prefix(series, category):
	"""`MW01-W-` for series MW01 and category Window, or None when the series or the category is not known."""
	series, code = str(series or "").strip(), CATEGORY_CODES.get(category)
	return f"{series}-{code}-" if series and code else None


def _sequence(ref, prefix):
	tail = str(ref or "")[len(prefix):] if str(ref or "").startswith(prefix) else ""
	return int(tail) if tail.isdigit() else None


def assign_opening_refs(rows, taken=()):
	"""Opening numbers `<series>-<category code>-<nn>` for the rows that need one: [(row index, number)].

	The sequence restarts for every combination of series and category and continues after the numbers already `taken` (the openings of
	the enquiry) and the numbers kept by other rows. A row that already has a number of its own series and category keeps it, so saving
	again never renumbers an opening; a row whose series or category changed, or that repeats another row's number, gets a new one.
	Rows without a series are left alone."""
	last, kept, changes = {}, set(), []
	prefixes = {opening_prefix(r.get("opening_series"), r.get("product_category")) for r in rows} - {None}
	for ref in list(taken) + [r.get("opening_ref") for r in rows]:
		for prefix in prefixes:
			number = _sequence(ref, prefix)
			if number is not None:
				last[prefix] = max(last.get(prefix, 0), number)
	for i, row in enumerate(rows):
		prefix = opening_prefix(row.get("opening_series"), row.get("product_category"))
		if not prefix:
			continue
		ref = row.get("opening_ref")
		if _sequence(ref, prefix) is not None and ref not in kept:
			kept.add(ref)
			continue
		last[prefix] = last.get(prefix, 0) + 1
		number = f"{prefix}{last[prefix]:02d}"
		kept.add(number)
		changes.append((i, number))
	return changes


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
