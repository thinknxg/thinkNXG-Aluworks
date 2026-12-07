"""Panel-grid geometry for window and door layouts (framework-free).

A layout is `columns x rows` cells. Overall size W x H is the outer frame. The frame face (FRAME) is removed
from every side; vertical mullions and horizontal transoms are `MULLION` wide. Panel (cell) sizes are the
space between those members. Unspecified panel widths/heights share what is left equally.
"""

PANEL_TYPES = (
	"Fixed", "Sliding Left", "Sliding Right", "Casement Left", "Casement Right", "Tilt and Turn Left",
	"Tilt and Turn Right", "Top Hung", "Door Leaf Left", "Door Leaf Right", "Louver",
)
NON_OPENING = ("Fixed", "Louver")
MAX_COLUMNS, MAX_ROWS = 8, 6
TOLERANCE_MM = 0.5


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def template_errors(v):
	errors = []
	cols, rows = int(_flt(v.get("columns"))), int(_flt(v.get("rows")))
	if not 1 <= cols <= MAX_COLUMNS:
		errors.append(f"Columns must be between 1 and {MAX_COLUMNS}")
	if not 1 <= rows <= MAX_ROWS:
		errors.append(f"Rows must be between 1 and {MAX_ROWS}")
	if _flt(v.get("frame_face_mm")) < 0 or _flt(v.get("mullion_face_mm")) < 0:
		errors.append("Frame and mullion face widths cannot be negative")
	panels = v.get("panels") or []
	seen = {}
	for i, p in enumerate(panels, 1):
		r, c, t = int(_flt(p.get("row_no"))), int(_flt(p.get("col_no"))), p.get("panel_type")
		if t not in PANEL_TYPES:
			errors.append(f"Panel row {i}: unknown panel type {t}")
		if not (1 <= r <= max(rows, 1) and 1 <= c <= max(cols, 1)):
			errors.append(f"Panel row {i}: cell ({r}, {c}) is outside the {rows} x {cols} grid")
			continue
		if (r, c) in seen:
			errors.append(f"Panel row {i}: cell ({r}, {c}) is already defined in row {seen[(r, c)]}")
		seen[(r, c)] = i
	if 1 <= cols <= MAX_COLUMNS and 1 <= rows <= MAX_ROWS:
		missing = [(r, c) for r in range(1, rows + 1) for c in range(1, cols + 1) if (r, c) not in seen]
		if missing:
			errors.append("Every grid cell needs a panel; missing (row, column): " + ", ".join(f"({r}, {c})" for r, c in missing))
	return errors


def split_sizes(total, specified, count, label):
	"""Divide `total` into `count` sizes. `specified` maps 1-based index -> size. Returns (sizes, errors)."""
	errors, sizes = [], [None] * count
	for idx, size in specified.items():
		if not 1 <= idx <= count:
			errors.append(f"{label} {idx} does not exist (layout has {count})")
		elif size <= 0:
			errors.append(f"{label} {idx} size must be greater than zero")
		else:
			sizes[idx - 1] = size
	if errors:
		return None, errors
	fixed = sum(s for s in sizes if s)
	free = [i for i, s in enumerate(sizes) if s is None]
	remaining = total - fixed
	if free:
		if remaining <= 0:
			return None, [f"No room left for the unspecified {label.lower()}s: {fixed:g} mm is already used of {total:g} mm"]
		share = round(remaining / len(free), 3)
		for i in free:
			sizes[i] = share
	elif abs(remaining) > TOLERANCE_MM:
		return None, [f"{label} sizes add up to {fixed:g} mm but {total:g} mm is available"]
	return sizes, []


def divisions_by_axis(divisions):
	out = {"Column": {}, "Row": {}}
	for d in divisions or []:
		axis = d.get("axis")
		if axis in out:
			out[axis][int(_flt(d.get("index")))] = _flt(d.get("size_mm"))
	return out


def geometry(width, height, template, divisions=None):
	"""Return (geometry dict, errors). `template` needs columns, rows, frame_face_mm, mullion_face_mm, panels."""
	width, height = _flt(width), _flt(height)
	cols, rows = int(_flt(template.get("columns"))), int(_flt(template.get("rows")))
	frame, mull = _flt(template.get("frame_face_mm")), _flt(template.get("mullion_face_mm"))
	errors = []
	if width <= 0 or height <= 0:
		return None, ["Width and height must be greater than zero"]
	clear_w, clear_h = width - 2 * frame, height - 2 * frame
	avail_w, avail_h = clear_w - (cols - 1) * mull, clear_h - (rows - 1) * mull
	if avail_w <= 0 or avail_h <= 0:
		return None, ["The overall size is too small for this layout's frame and mullions"]
	spec = divisions_by_axis(divisions)
	col_w, e1 = split_sizes(avail_w, spec["Column"], cols, "Column")
	row_h, e2 = split_sizes(avail_h, spec["Row"], rows, "Row")
	errors.extend(e1 + e2)
	if errors:
		return None, errors
	types = {(int(_flt(p.get("row_no"))), int(_flt(p.get("col_no")))): p.get("panel_type") for p in template.get("panels") or []}
	panels, idx = [], 0
	y = frame
	for r in range(1, rows + 1):
		x = frame
		for c in range(1, cols + 1):
			idx += 1
			panels.append(
				{"index": idx, "row": r, "col": c, "type": types.get((r, c), "Fixed"),
				 "x": round(x, 3), "y": round(y, 3), "w": col_w[c - 1], "h": row_h[r - 1]}
			)
			x += col_w[c - 1] + mull
		y += row_h[r - 1] + mull
	mullions = [
		{"x": round(frame + sum(col_w[:k]) + (k - 1) * mull, 3), "y": frame, "w": mull, "h": clear_h}
		for k in range(1, cols)
	]
	transoms = [
		{"x": frame, "y": round(frame + sum(row_h[:k]) + (k - 1) * mull, 3), "w": clear_w, "h": mull}
		for k in range(1, rows)
	]
	geo = {
		"width": width, "height": height, "frame": frame, "mullion": mull, "clear_w": clear_w, "clear_h": clear_h,
		"columns": cols, "rows": rows, "col_widths": col_w, "row_heights": row_h,
		"panels": panels, "mullions": mullions, "transoms": transoms,
	}
	return geo, []


def apply_panel_overrides(layout, overrides):
	"""Return (layout, errors). Cells named in `overrides` get the overriding panel type; `layout` is not modified.

	An override is {"row_no", "col_no", "panel_type"} and belongs to a Product Configuration: the Layout Template
	stays the default, the configuration records only the cells that differ.
	"""
	given = [o for o in (overrides or []) if o.get("panel_type") or o.get("row_no") or o.get("col_no")]
	if not given:
		return layout, []
	cols, rows = int(_flt(layout.get("columns"))), int(_flt(layout.get("rows")))
	errors, wanted = [], {}
	for i, o in enumerate(given, 1):
		r, c, t = int(_flt(o.get("row_no"))), int(_flt(o.get("col_no"))), o.get("panel_type")
		if t not in PANEL_TYPES:
			errors.append(f"Panel type change {i}: unknown panel type {t}")
		elif not (1 <= r <= rows and 1 <= c <= cols):
			errors.append(f"Panel type change {i}: cell ({r}, {c}) is outside the {rows} x {cols} layout")
		elif (r, c) in wanted:
			errors.append(f"Panel type change {i}: cell ({r}, {c}) is changed twice")
		else:
			wanted[(r, c)] = t
	if errors:
		return layout, errors
	merged = dict(layout)
	merged["panels"] = [
		{**dict(p), "panel_type": wanted.get((int(_flt(p.get("row_no"))), int(_flt(p.get("col_no")))), p.get("panel_type"))}
		for p in layout.get("panels") or []
	]
	return merged, []
