"""Drawing-editor edit rules (framework-free).

The browser only reports what the user did (drag divider 2 by 37 mm, drop "Fixed" on cell 1,2, add a column).
This module decides the outcome, so the rules are identical for every client and are unit tested here.

Two kinds of drawing are edited:

* a Product Configuration: panel widths/heights (stored as `divisions`) and per-cell panel type changes
  (stored as `panel_overrides`). The grid itself (columns x rows) comes from the Layout Template and is not edited.
* a Layout Template: the grid itself (add/remove columns and rows) and the default panel type of each cell.
"""

import math

from thinknxg_aluworks.utils.layout import (
	MAX_COLUMNS, MAX_ROWS, PANEL_TYPES, apply_panel_overrides, geometry,
)

SNAP_MM = 5.0
MIN_PANEL_MM = 100.0
AXES = ("Column", "Row")


def limits():
	"""Constants the browser needs to draw the editor."""
	return {
		"snap_mm": SNAP_MM, "min_panel_mm": MIN_PANEL_MM, "max_columns": MAX_COLUMNS, "max_rows": MAX_ROWS,
		"panel_types": list(PANEL_TYPES),
	}


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def _int(v):
	return int(_flt(v))


def snap(value, step=SNAP_MM):
	"""Round to the nearest multiple of `step` (halves round up, the same as the browser)."""
	if step <= 0:
		return round(value, 3)
	return round(math.floor(value / step + 0.5) * step, 3)


def move_divider(sizes, k, delta, step=SNAP_MM, minimum=MIN_PANEL_MM):
	"""Move divider `k` (1-based: between panel k and k+1) by `delta` mm. Returns (new sizes, errors).

	The two neighbours always keep their combined size, so the overall opening size never changes.
	"""
	count = len(sizes)
	if not 1 <= k < count:
		return None, [f"Divider {k} does not exist (there are {count} panels along this axis)"]
	pair = sizes[k - 1] + sizes[k]
	if pair < 2 * minimum:
		return None, [f"The two panels are too small to resize ({pair:g} mm together; each needs at least {minimum:g} mm)"]
	left = snap(sizes[k - 1] + delta, step)
	left = min(max(left, minimum), pair - minimum)
	out = list(sizes)
	out[k - 1] = round(left, 3)
	out[k] = round(pair - left, 3)
	return out, []


def division_rows(axis, sizes):
	"""Divisions to store for resolved `sizes`: all but the last panel; the last one takes what is left."""
	return [{"axis": axis, "index": i, "size_mm": round(s, 2)} for i, s in enumerate(sizes[:-1], 1)]


def _clean_divisions(divisions):
	return [
		{"axis": d["axis"], "index": _int(d.get("index")), "size_mm": _flt(d.get("size_mm"))}
		for d in divisions or [] if d.get("axis") in AXES and _int(d.get("index")) > 0
	]


def _clean_overrides(overrides):
	return [
		{"row_no": _int(o.get("row_no")), "col_no": _int(o.get("col_no")), "panel_type": o.get("panel_type")}
		for o in overrides or [] if o.get("panel_type") and _int(o.get("row_no")) > 0 and _int(o.get("col_no")) > 0
	]


def _replace_axis(divisions, axis, rows):
	keep = [d for d in divisions if d["axis"] != axis]
	return sorted(keep + rows, key=lambda d: (AXES.index(d["axis"]), d["index"]))


def apply_config_edit(state, layout, op):
	"""Apply one drawing edit to a configuration.

	`state`: width_mm, height_mm, divisions, panel_overrides. `layout`: the Layout Template (columns, rows,
	frame_face_mm, mullion_face_mm, panels). `op` is one of:
		{"type": "move_divider", "axis": "Column"|"Row", "k": 1.., "delta_mm": float}
		{"type": "reset_axis", "axis": "Column"|"Row"}					equal sizes again
		{"type": "set_panel_type", "row": r, "col": c, "panel_type": t}
		{"type": "reset_panel", "row": r, "col": c}					   back to the template's panel type
		{"type": "reset_all"}
	Returns {"errors": [...]} or {"errors": [], "divisions": [...], "panel_overrides": [...]}.
	"""
	divisions = _clean_divisions(state.get("divisions"))
	overrides = _clean_overrides(state.get("panel_overrides"))
	kind = op.get("type")
	if kind == "reset_all":
		return {"errors": [], "divisions": [], "panel_overrides": []}
	merged, errors = apply_panel_overrides(layout, overrides)
	if errors:
		return {"errors": errors}
	geo, errors = geometry(state.get("width_mm"), state.get("height_mm"), merged, divisions)
	if errors:
		return {"errors": errors}

	if kind in ("move_divider", "reset_axis"):
		axis = op.get("axis")
		if axis not in AXES:
			return {"errors": [f"Unknown axis {axis}"]}
		if kind == "reset_axis":
			return {"errors": [], "divisions": _replace_axis(divisions, axis, []), "panel_overrides": overrides}
		sizes = geo["col_widths"] if axis == "Column" else geo["row_heights"]
		new_sizes, errors = move_divider(sizes, _int(op.get("k")), _flt(op.get("delta_mm")))
		if errors:
			return {"errors": errors}
		rows = division_rows(axis, new_sizes)
		return {"errors": [], "divisions": _replace_axis(divisions, axis, rows), "panel_overrides": overrides}

	if kind in ("set_panel_type", "reset_panel"):
		r, c = _int(op.get("row")), _int(op.get("col"))
		base = {(_int(p.get("row_no")), _int(p.get("col_no"))): p.get("panel_type") for p in layout.get("panels") or []}
		if (r, c) not in base:
			return {"errors": [f"Cell ({r}, {c}) is not in the {geo['rows']} x {geo['columns']} layout"]}
		rest = [o for o in overrides if (o["row_no"], o["col_no"]) != (r, c)]
		if kind == "set_panel_type":
			t = op.get("panel_type")
			if t not in PANEL_TYPES:
				return {"errors": [f"Unknown panel type {t}"]}
			if t != base[(r, c)]:
				rest.append({"row_no": r, "col_no": c, "panel_type": t})
		rest.sort(key=lambda o: (o["row_no"], o["col_no"]))
		return {"errors": [], "divisions": divisions, "panel_overrides": rest}

	return {"errors": [f"Unknown edit {kind}"]}


# ---------------------------------------------------------------- layout template grid
def _grid(state):
	cols, rows = _int(state.get("columns")), _int(state.get("rows"))
	cells = {}
	for p in state.get("panels") or []:
		r, c, t = _int(p.get("row_no")), _int(p.get("col_no")), p.get("panel_type")
		if 1 <= r <= rows and 1 <= c <= cols and t in PANEL_TYPES:
			cells[(r, c)] = t
	return cols, rows, cells


def _state(cols, rows, cells):
	return {
		"errors": [], "columns": cols, "rows": rows,
		"panels": [{"row_no": r, "col_no": c, "panel_type": cells.get((r, c), "Fixed")} for r in range(1, rows + 1) for c in range(1, cols + 1)],
	}


def _insert_line(cells, axis, after):
	"""Open a new empty row (axis 0) or column (axis 1) after position `after`; later cells shift by one."""
	out = {}
	for (r, c), t in cells.items():
		pos = r if axis == 0 else c
		if pos > after:
			r, c = (r + 1, c) if axis == 0 else (r, c + 1)
		out[(r, c)] = t
	return out


def _remove_line(cells, axis, at):
	out = {}
	for (r, c), t in cells.items():
		pos = r if axis == 0 else c
		if pos == at:
			continue
		if pos > at:
			r, c = (r - 1, c) if axis == 0 else (r, c - 1)
		out[(r, c)] = t
	return out


def apply_template_edit(state, op):
	"""Apply one drawing edit to a Layout Template: columns, rows and default panel types.

	`state`: columns, rows, panels. `op` is one of:
		{"type": "complete"}									 fill missing cells with Fixed, drop cells outside the grid
		{"type": "set_panel_type", "row": r, "col": c, "panel_type": t}
		{"type": "add_column", "after": 0..columns}			  new Fixed column to the right of `after` (0 = at the left)
		{"type": "remove_column", "index": 1..columns}
		{"type": "add_row", "after": 0..rows} / {"type": "remove_row", "index": 1..rows}
	Returns {"errors": [...]} or {"errors": [], "columns", "rows", "panels"} with a complete grid.
	"""
	cols, rows, cells = _grid(state)
	kind = op.get("type")
	if not (1 <= cols <= MAX_COLUMNS and 1 <= rows <= MAX_ROWS):
		return {"errors": [f"Columns must be 1 to {MAX_COLUMNS} and rows 1 to {MAX_ROWS} before the drawing can be edited"]}
	if kind == "complete":
		return _state(cols, rows, cells)
	if kind == "set_panel_type":
		r, c, t = _int(op.get("row")), _int(op.get("col")), op.get("panel_type")
		if not (1 <= r <= rows and 1 <= c <= cols):
			return {"errors": [f"Cell ({r}, {c}) is outside the {rows} x {cols} grid"]}
		if t not in PANEL_TYPES:
			return {"errors": [f"Unknown panel type {t}"]}
		cells[(r, c)] = t
		return _state(cols, rows, cells)
	if kind in ("add_column", "add_row"):
		column = kind == "add_column"
		count, cap, name = (cols, MAX_COLUMNS, "columns") if column else (rows, MAX_ROWS, "rows")
		after = _int(op.get("after", count))
		if not 0 <= after <= count:
			return {"errors": [f"Cannot add after {name[:-1]} {after}"]}
		if count + 1 > cap:
			return {"errors": [f"A layout can have at most {cap} {name}"]}
		cells = _insert_line(cells, 1 if column else 0, after)
		return _state(cols + 1, rows, cells) if column else _state(cols, rows + 1, cells)
	if kind in ("remove_column", "remove_row"):
		column = kind == "remove_column"
		count, name = (cols, "column") if column else (rows, "row")
		at = _int(op.get("index"))
		if not 1 <= at <= count:
			return {"errors": [f"There is no {name} {at}"]}
		if count == 1:
			return {"errors": [f"A layout needs at least one {name}"]}
		cells = _remove_line(cells, 1 if column else 0, at)
		return _state(cols - 1, rows, cells) if column else _state(cols, rows - 1, cells)
	return {"errors": [f"Unknown edit {kind}"]}
