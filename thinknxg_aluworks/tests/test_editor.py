import json
import unittest

from thinknxg_aluworks.calculators import pipeline as P
from thinknxg_aluworks.tests.test_pipeline import CATALOG, CFG, LAYOUT, RULES
from thinknxg_aluworks.utils import editor as E
from thinknxg_aluworks.utils.layout import MAX_COLUMNS, MAX_ROWS, apply_panel_overrides, geometry, template_errors

MOVE_CASES = json.loads('[[[800, 800], 1, 50, [850, 750]], [[800, 800], 1, 52, [850, 750]], [[800, 800], 1, -52.4, [750, 850]], [[800, 800], 1, 2.5, [805, 795]], [[800, 800], 1, -2.5, [800, 800]], [[800, 800], 1, -1000, [100, 1500]], [[800, 800], 1, 1000, [1500, 100]], [[500, 600, 700], 2, 100, [500, 700, 600]], [[533.333, 533.333, 533.334], 1, 0, [535, 531.666, 533.334]], [[800, 800], 2, 10, null], [[800, 800], 0, 10, null], [[90, 90], 1, 5, null]]')


def tpl(cols, rows, types=None, frame=50, mull=60):
	types = types or ["Fixed"] * (cols * rows)
	panels = [{"row_no": r, "col_no": c, "panel_type": types[(r - 1) * cols + c - 1]} for r in range(1, rows + 1) for c in range(1, cols + 1)]
	return {"columns": cols, "rows": rows, "frame_face_mm": frame, "mullion_face_mm": mull, "panels": panels}


def types_of(state):
	return {(p["row_no"], p["col_no"]): p["panel_type"] for p in state["panels"]}


class TestMoveDivider(unittest.TestCase):
	def test_cases(self):
		for sizes, k, delta, expected in MOVE_CASES:
			out, errors = E.move_divider(sizes, k, delta)
			if expected is None:
				self.assertIsNone(out, (sizes, k, delta))
				self.assertTrue(errors)
			else:
				self.assertEqual(errors, [])
				self.assertEqual(out, expected, (sizes, k, delta))
				self.assertAlmostEqual(sum(out), sum(sizes), places=2)

	def test_snap_rounds_halves_up(self):
		self.assertEqual(E.snap(2.5), 5)
		self.assertEqual(E.snap(-2.5), 0)
		self.assertEqual(E.snap(7.4), 5)
		self.assertEqual(E.snap(7.5), 10)
		self.assertEqual(E.snap(12.3, 0), 12.3)

	def test_division_rows_leave_the_last_panel_implicit(self):
		rows = E.division_rows("Column", [625, 428.334, 526.666])
		self.assertEqual([(r["index"], r["size_mm"]) for r in rows], [(1, 625), (2, 428.33)])
		self.assertEqual(E.division_rows("Row", [1000]), [])


class TestConfigEdit(unittest.TestCase):
	LAYOUT = tpl(3, 2, ["Fixed", "Casement Left", "Fixed", "Fixed", "Top Hung", "Fixed"])
	STATE = {"width_mm": 1800, "height_mm": 1200, "divisions": [], "panel_overrides": []}

	def edit(self, op, state=None):
		return E.apply_config_edit(state or self.STATE, self.LAYOUT, op)

	def widths(self, out, state=None):
		s = dict(state or self.STATE)
		s["divisions"] = out["divisions"]
		geo, errors = geometry(s["width_mm"], s["height_mm"], self.LAYOUT, s["divisions"])
		self.assertEqual(errors, [])
		return geo

	def test_drag_keeps_overall_size_and_neighbour_total(self):
		out = self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		self.assertEqual(out["errors"], [])
		geo = self.widths(out)
		self.assertEqual(geo["col_widths"][0], 625)
		self.assertAlmostEqual(sum(geo["col_widths"]) + 2 * 60 + 2 * 50, 1800, places=1)
		self.assertAlmostEqual(geo["col_widths"][2], 1580 / 3, places=1)  # the other panel is untouched

	def test_second_drag_replaces_not_duplicates(self):
		first = self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		state = {**self.STATE, "divisions": first["divisions"]}
		second = self.edit({"type": "move_divider", "axis": "Column", "k": 2, "delta_mm": -50}, state)
		self.assertEqual(second["errors"], [])
		indexes = [d["index"] for d in second["divisions"] if d["axis"] == "Column"]
		self.assertEqual(indexes, [1, 2])
		geo = self.widths(second, state)
		self.assertEqual(geo["col_widths"][0], 625)  # first drag kept
		self.assertAlmostEqual(sum(geo["col_widths"]), 1580, places=1)

	def test_rows_are_independent_of_columns(self):
		col = self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		state = {**self.STATE, "divisions": col["divisions"]}
		row = self.edit({"type": "move_divider", "axis": "Row", "k": 1, "delta_mm": -100}, state)
		self.assertEqual([d["axis"] for d in row["divisions"]], ["Column", "Column", "Row"])
		geo = self.widths(row, state)
		self.assertEqual(geo["row_heights"], [420, 620])

	def test_clamped_to_minimum_panel(self):
		out = self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": -5000})
		self.assertEqual(self.widths(out)["col_widths"][0], E.MIN_PANEL_MM)

	def test_reset_axis_only_clears_that_axis(self):
		both = self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		state = {**self.STATE, "divisions": both["divisions"] + [{"axis": "Row", "index": 1, "size_mm": 400}]}
		out = self.edit({"type": "reset_axis", "axis": "Column"}, state)
		self.assertEqual(out["divisions"], [{"axis": "Row", "index": 1, "size_mm": 400}])

	def test_panel_type_override_lifecycle(self):
		out = self.edit({"type": "set_panel_type", "row": 1, "col": 1, "panel_type": "Casement Right"})
		self.assertEqual(out["panel_overrides"], [{"row_no": 1, "col_no": 1, "panel_type": "Casement Right"}])
		state = {**self.STATE, "panel_overrides": out["panel_overrides"]}
		same = self.edit({"type": "set_panel_type", "row": 1, "col": 1, "panel_type": "Fixed"}, state)  # the template's own type
		self.assertEqual(same["panel_overrides"], [])
		again = self.edit({"type": "set_panel_type", "row": 2, "col": 2, "panel_type": "Louver"}, state)
		self.assertEqual([(o["row_no"], o["col_no"]) for o in again["panel_overrides"]], [(1, 1), (2, 2)])
		reset = self.edit({"type": "reset_panel", "row": 1, "col": 1}, state)
		self.assertEqual(reset["panel_overrides"], [])
		everything = self.edit({"type": "reset_all"}, {**self.STATE, "divisions": [{"axis": "Row", "index": 1, "size_mm": 400}], "panel_overrides": again["panel_overrides"]})
		self.assertEqual((everything["divisions"], everything["panel_overrides"]), ([], []))

	def test_override_is_applied_to_the_drawing_not_the_template(self):
		merged, errors = apply_panel_overrides(self.LAYOUT, [{"row_no": 1, "col_no": 1, "panel_type": "Louver"}])
		self.assertEqual(errors, [])
		geo, _ = geometry(1800, 1200, merged)
		self.assertEqual(geo["panels"][0]["type"], "Louver")
		self.assertEqual(self.LAYOUT["panels"][0]["panel_type"], "Fixed")

	def test_bad_requests_are_errors_not_exceptions(self):
		for op in (
			{"type": "set_panel_type", "row": 1, "col": 1, "panel_type": "Rocket"},
			{"type": "set_panel_type", "row": 9, "col": 1, "panel_type": "Fixed"},
			{"type": "reset_panel", "row": 1, "col": 9},
			{"type": "move_divider", "axis": "Diagonal", "k": 1, "delta_mm": 5},
			{"type": "move_divider", "axis": "Column", "k": 3, "delta_mm": 5},
			{"type": "explode"},
		):
			out = self.edit(op)
			self.assertTrue(out["errors"], op)
			self.assertNotIn("divisions", out)
		self.assertTrue(self.edit({"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 5}, {**self.STATE, "width_mm": 0})["errors"])

	def test_existing_bad_overrides_are_reported(self):
		for bad in (
			[{"row_no": 5, "col_no": 1, "panel_type": "Fixed"}],
			[{"row_no": 1, "col_no": 1, "panel_type": "Nope"}],
			[{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}, {"row_no": 1, "col_no": 1, "panel_type": "Louver"}],
		):
			self.assertTrue(apply_panel_overrides(self.LAYOUT, bad)[1], bad)
		self.assertEqual(apply_panel_overrides(self.LAYOUT, [])[1], [])
		self.assertIs(apply_panel_overrides(self.LAYOUT, None)[0], self.LAYOUT)

	def test_pipeline_uses_the_overrides(self):
		base = P.run(dict(CFG), LAYOUT, RULES, CATALOG)
		changed = P.run({**CFG, "panel_overrides": [{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}]}, LAYOUT, RULES, CATALOG)
		self.assertEqual(changed["errors"], [])
		self.assertEqual(base["geometry"]["panels"][0]["type"], "Sliding Left")
		self.assertEqual(changed["geometry"]["panels"][0]["type"], "Fixed")
		first = [c for c in changed["components"] if c["panel_no"] == 1]
		self.assertTrue(first and all(c["panel_type"] == "Fixed" for c in first))
		bad = P.run({**CFG, "panel_overrides": [{"row_no": 4, "col_no": 1, "panel_type": "Fixed"}]}, LAYOUT, RULES, CATALOG)
		self.assertTrue(bad["errors"])


class TestTemplateEdit(unittest.TestCase):
	def state(self, cols, rows, types=None):
		t = tpl(cols, rows, types)
		return {"columns": cols, "rows": rows, "panels": t["panels"]}

	def ok(self, out):
		self.assertEqual(out["errors"], [], out)
		self.assertEqual(template_errors({**out, "frame_face_mm": 50, "mullion_face_mm": 60}), [])
		return out

	def test_add_column_at_the_end_by_default(self):
		out = self.ok(E.apply_template_edit(self.state(2, 1, ["Sliding Left", "Sliding Right"]), {"type": "add_column"}))
		self.assertEqual(out["columns"], 3)
		self.assertEqual(types_of(out), {(1, 1): "Sliding Left", (1, 2): "Sliding Right", (1, 3): "Fixed"})

	def test_add_column_at_the_left_shifts_the_rest(self):
		out = self.ok(E.apply_template_edit(self.state(2, 2, ["Casement Left", "Casement Right", "Top Hung", "Louver"]), {"type": "add_column", "after": 0}))
		self.assertEqual(
			types_of(out),
			{(1, 1): "Fixed", (1, 2): "Casement Left", (1, 3): "Casement Right", (2, 1): "Fixed", (2, 2): "Top Hung", (2, 3): "Louver"},
		)

	def test_remove_column_and_row(self):
		start = self.state(3, 2, ["Fixed", "Casement Left", "Louver", "Top Hung", "Fixed", "Casement Right"])
		out = self.ok(E.apply_template_edit(start, {"type": "remove_column", "index": 2}))
		self.assertEqual((out["columns"], types_of(out)), (2, {(1, 1): "Fixed", (1, 2): "Louver", (2, 1): "Top Hung", (2, 2): "Casement Right"}))
		out = self.ok(E.apply_template_edit(start, {"type": "remove_row", "index": 1}))
		self.assertEqual((out["rows"], types_of(out)), (1, {(1, 1): "Top Hung", (1, 2): "Fixed", (1, 3): "Casement Right"}))

	def test_add_row_in_the_middle(self):
		out = self.ok(E.apply_template_edit(self.state(1, 2, ["Fixed", "Top Hung"]), {"type": "add_row", "after": 1}))
		self.assertEqual((out["rows"], types_of(out)), (3, {(1, 1): "Fixed", (2, 1): "Fixed", (3, 1): "Top Hung"}))

	def test_limits(self):
		self.assertTrue(E.apply_template_edit(self.state(MAX_COLUMNS, 1), {"type": "add_column"})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(1, MAX_ROWS), {"type": "add_row"})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(1, 1), {"type": "remove_column", "index": 1})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(1, 1), {"type": "remove_row", "index": 1})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(2, 2), {"type": "remove_column", "index": 3})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(2, 2), {"type": "add_column", "after": 5})["errors"])

	def test_set_panel_type(self):
		out = self.ok(E.apply_template_edit(self.state(2, 1), {"type": "set_panel_type", "row": 1, "col": 2, "panel_type": "Louver"}))
		self.assertEqual(types_of(out)[(1, 2)], "Louver")
		self.assertTrue(E.apply_template_edit(self.state(2, 1), {"type": "set_panel_type", "row": 2, "col": 1, "panel_type": "Louver"})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(2, 1), {"type": "set_panel_type", "row": 1, "col": 1, "panel_type": "Nope"})["errors"])

	def test_complete_fills_missing_and_drops_stray_cells(self):
		start = {"columns": 2, "rows": 2, "panels": [
			{"row_no": 1, "col_no": 1, "panel_type": "Casement Left"}, {"row_no": 5, "col_no": 5, "panel_type": "Louver"},
		]}
		out = self.ok(E.apply_template_edit(start, {"type": "complete"}))
		self.assertEqual(len(out["panels"]), 4)
		self.assertEqual(types_of(out)[(1, 1)], "Casement Left")

	def test_grid_must_be_in_range_to_edit(self):
		self.assertTrue(E.apply_template_edit({"columns": 0, "rows": 1, "panels": []}, {"type": "complete"})["errors"])
		self.assertTrue(E.apply_template_edit(self.state(1, 1), {"type": "explode"})["errors"])

	def test_limits_payload(self):
		lim = E.limits()
		self.assertEqual((lim["snap_mm"], lim["min_panel_mm"], lim["max_columns"], lim["max_rows"]), (5.0, 100.0, 8, 6))
		self.assertIn("Fixed", lim["panel_types"])
