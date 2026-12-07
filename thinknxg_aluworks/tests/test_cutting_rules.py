import unittest

from thinknxg_aluworks.cutting import rules as R


def piece(i, length, ref="W1", element="Frame", angle=""):
	return {"id": i, "profile": "P", "colour": "", "length": length, "opening_ref": ref, "element": element, "cut_angle": angle}


def pane(i, w, h, ref="W1"):
	return {"id": i, "spec": "G", "w": w, "h": h, "opening_ref": ref, "element": "Pane"}


class TestPiecesFromOpenings(unittest.TestCase):
	def opening(self, **kw):
		base = {
			"opening_ref": "W1", "quantity": 2, "colour_finish": "RAL 9016", "glass_specification": "G6",
			"components": [
				{"component_kind": "Profile", "profile": "P1", "element": "Frame top", "qty": 2, "length_mm": 1000, "cut_angle": "45/45"},
				{"component_kind": "Glass", "element": "Pane", "qty": 1, "width_mm": 900, "height_mm": 1400},
				{"component_kind": "Hardware", "qty": 1},
			],
		}
		base.update(kw)
		return base

	def test_every_unit_of_every_opening_is_a_piece(self):
		bars, glass, warnings = R.pieces_from_openings([self.opening()])
		self.assertEqual(len(bars), 4)
		self.assertEqual(len(glass), 2)
		self.assertEqual(warnings, [])
		self.assertEqual({b["colour"] for b in bars}, {"RAL 9016"})
		self.assertEqual(bars[0]["cut_angle"], "45/45")
		self.assertEqual([b["id"] for b in bars], [1, 2, 3, 4])
		self.assertEqual(glass[0]["spec"], "G6")

	def test_hardware_is_not_cut(self):
		bars, glass, _w = R.pieces_from_openings([self.opening()])
		self.assertEqual(len(bars) + len(glass), 6)

	def test_missing_data_is_reported_not_guessed(self):
		o = self.opening(components=[
			{"component_kind": "Profile", "profile": "", "element": "A", "qty": 1, "length_mm": 500},
			{"component_kind": "Profile", "profile": "P1", "element": "B", "qty": 1, "length_mm": 0},
			{"component_kind": "Glass", "element": "C", "qty": 1, "width_mm": 0, "height_mm": 100},
		])
		bars, glass, warnings = R.pieces_from_openings([o])
		self.assertEqual((bars, glass), ([], []))
		self.assertEqual(len(warnings), 3)

	def test_glass_without_a_specification_is_reported(self):
		bars, glass, warnings = R.pieces_from_openings([self.opening(glass_specification=None)])
		self.assertEqual(glass, [])
		self.assertTrue(any("glass specification" in w for w in warnings))

	def test_zero_quantity_opening_is_skipped_with_a_warning(self):
		bars, glass, warnings = R.pieces_from_openings([self.opening(quantity=0)])
		self.assertEqual((bars, glass), ([], []))
		self.assertEqual(len(warnings), 1)

	def test_fractional_quantity_rounds_up_and_warns(self):
		o = self.opening(quantity=1, components=[{"component_kind": "Profile", "profile": "P1", "element": "A", "qty": 1.5, "length_mm": 800}])
		bars, _g, warnings = R.pieces_from_openings([o])
		self.assertEqual(len(bars), 2)
		self.assertEqual(len(warnings), 1)

	def test_absurd_piece_counts_are_refused(self):
		o = self.opening(quantity=30000, components=[{"component_kind": "Profile", "profile": "P1", "element": "A", "qty": 1, "length_mm": 800}])
		self.assertRaises(ValueError, R.pieces_from_openings, [o])


class TestBars(unittest.TestCase):
	def test_three_pieces_share_a_bar(self):
		r = R.optimise_bars([piece(1, 2000), piece(2, 2000), piece(3, 1500)], 6000, 3, 10, [], 300)
		self.assertEqual(len(r["bars"]), 1)
		b = r["bars"][0]
		self.assertEqual(b["source"], "New Bar")
		self.assertEqual([p["length"] for p in b["pieces"]], [2000, 2000, 1500])
		self.assertEqual(b["remainder_mm"], 471)
		self.assertEqual(b["remainder_kind"], "Reusable Offcut")
		self.assertEqual(b["loss_mm"], 29)
		self.assertEqual(b["waste_mm"], 29)
		self.assertEqual(b["positions"], [10, 2013, 4016])

	def test_a_bar_balances_to_its_stock_length(self):
		r = R.optimise_bars([piece(i, v) for i, v in enumerate([2300, 1900, 1750, 1200, 1200, 980, 640, 500, 450], 1)], 6000, 3, 10, [], 300)
		for b in r["bars"]:
			self.assertAlmostEqual(b["stock_mm"], b["loss_mm"] + b["used_mm"] + b["remainder_mm"], places=3)

	def test_the_next_piece_opens_a_second_bar_when_it_does_not_fit(self):
		r = R.optimise_bars([piece(1, 2000), piece(2, 2000), piece(3, 1500), piece(4, 500)], 6000, 3, 10, [], 300)
		self.assertEqual(len(r["bars"]), 2)
		self.assertEqual(sum(len(b["pieces"]) for b in r["bars"]), 4)

	def test_longest_piece_goes_first(self):
		r = R.optimise_bars([piece(1, 500), piece(2, 2500), piece(3, 1000)], 6000, 0, 0, [], 300)
		self.assertEqual([p["length"] for p in r["bars"][0]["pieces"]], [2500, 1000, 500])

	def test_an_exactly_used_bar_has_no_remainder(self):
		r = R.optimise_bars([piece(1, 1000), piece(2, 1000)], 2010, 0, 5, [], 300)
		b = r["bars"][0]
		self.assertEqual((b["remainder_mm"], b["remainder_kind"], b["loss_mm"]), (0, "None", 10))

	def test_the_last_piece_needs_no_kerf_after_it(self):
		r = R.optimise_bars([piece(1, 1000), piece(2, 1000)], 2003, 3, 0, [], 300)
		self.assertEqual(len(r["bars"]), 1)
		b = r["bars"][0]
		self.assertEqual((b["remainder_mm"], b["loss_mm"]), (0, 3))

	def test_one_millimetre_short_opens_another_bar(self):
		r = R.optimise_bars([piece(1, 1000), piece(2, 1000)], 2002, 3, 0, [], 300)
		self.assertEqual(len(r["bars"]), 2)

	def test_small_remainders_are_scrap(self):
		r = R.optimise_bars([piece(1, 5700)], 6000, 0, 10, [], 300)
		b = r["bars"][0]
		self.assertEqual(b["remainder_mm"], 280)
		self.assertEqual(b["remainder_kind"], "Scrap")
		self.assertEqual(b["waste_mm"], 300)

	def test_a_piece_longer_than_the_bar_is_not_placed(self):
		r = R.optimise_bars([piece(1, 5990), piece(2, 1000)], 6000, 0, 10, [], 300)
		self.assertEqual([p["id"] for p in r["unplaced"]], [1])
		self.assertEqual(len(r["bars"]), 1)

	def test_offcuts_are_used_smallest_first_and_before_new_bars(self):
		offcuts = [{"id": "O1", "length": 1500}, {"id": "O2", "length": 800}]
		r = R.optimise_bars([piece(1, 700), piece(2, 1200)], 6000, 0, 10, offcuts, 300)
		self.assertEqual([(b["source"], b["offcut"]) for b in r["bars"]], [("Offcut", "O2"), ("Offcut", "O1")])
		o1 = next(b for b in r["bars"] if b["offcut"] == "O1")
		o2 = next(b for b in r["bars"] if b["offcut"] == "O2")
		self.assertEqual((o1["remainder_mm"], o1["remainder_kind"]), (300, "Reusable Offcut"))
		self.assertEqual((o2["remainder_mm"], o2["remainder_kind"]), (100, "Scrap"))
		self.assertEqual(o1["loss_mm"], 0)

	def test_unused_offcuts_are_left_out(self):
		r = R.optimise_bars([piece(1, 700)], 6000, 0, 10, [{"id": "O1", "length": 600}, {"id": "O2", "length": 900}], 300)
		self.assertEqual([b["offcut"] for b in r["bars"]], ["O2"])

	def test_an_offcut_too_short_for_the_piece_is_ignored(self):
		r = R.optimise_bars([piece(1, 700)], 6000, 0, 10, [{"id": "O1", "length": 600}], 300)
		self.assertEqual([b["source"] for b in r["bars"]], ["New Bar"])

	def test_a_reusable_remainder_is_never_counted_as_waste(self):
		r = R.optimise_bars([piece(1, 1000)], 6000, 3, 10, [], 300)
		b = r["bars"][0]
		self.assertEqual(b["remainder_kind"], "Reusable Offcut")
		self.assertEqual(b["waste_mm"], 23)

	def test_a_zero_threshold_never_registers_offcuts(self):
		r = R.optimise_bars([piece(1, 1000)], 6000, 0, 0, [], 0)
		self.assertEqual(r["bars"][0]["remainder_kind"], "Scrap")

	def test_every_piece_is_placed_exactly_once(self):
		pieces = [piece(i, 300 + (i * 137) % 2200) for i in range(1, 60)]
		r = R.optimise_bars(pieces, 6000, 3, 10, [{"id": "O1", "length": 1200}], 300)
		ids = [p["id"] for b in r["bars"] for p in b["pieces"]]
		self.assertEqual(sorted(ids), sorted(p["id"] for p in pieces))
		for b in r["bars"]:
			self.assertGreaterEqual(b["remainder_mm"], 0)
			self.assertLessEqual(b["used_mm"] + b["loss_mm"] + b["remainder_mm"], b["stock_mm"] + 1e-6)

	def test_describe_cuts_groups_equal_lengths(self):
		self.assertEqual(R.describe_cuts([piece(1, 2000), piece(2, 2000), piece(3, 1500.5)]), "2 x 2000, 1 x 1500.5")
		self.assertEqual(R.describe_cuts([]), "")


class TestPlanBars(unittest.TestCase):
	profiles = {"P": {"bar_mm": 6000, "item": "ITEM-P"}, "Q": {"bar_mm": 0, "item": None}}

	def test_groups_by_profile_and_colour_and_numbers_the_bars(self):
		pieces = [piece(1, 2000), piece(2, 2000), dict(piece(3, 1000), colour="RAL"), dict(piece(4, 1000), profile="P", colour="RAL")]
		r = R.plan_bars(pieces, self.profiles, 3, 10, 300)
		self.assertEqual([(s["profile"], s["colour"], s["new_bars"]) for s in r["summary"]], [("P", "", 1), ("P", "RAL", 1)])
		self.assertEqual([b["bar_no"] for b in r["bars"]], [1, 2])
		self.assertEqual(r["summary"][0]["item"], "ITEM-P")

	def test_offcuts_of_another_colour_are_not_used(self):
		offs = [{"id": "O1", "profile": "P", "colour": "BLACK", "length": 3000}, {"id": "O2", "profile": "P", "colour": "", "length": 3000}]
		r = R.plan_bars([piece(1, 1000)], self.profiles, 3, 10, 300, offs)
		self.assertEqual(r["bars"][0]["offcut"], "O2")

	def test_waste_percent_uses_the_stock_length(self):
		r = R.plan_bars([piece(1, 2000), piece(2, 2000), piece(3, 1500)], self.profiles, 3, 10, 300)
		s = r["summary"][0]
		self.assertEqual(s["waste_percent"], round(100 * 29 / 6000, 2))
		self.assertEqual(s["reusable_m"], 0.471)
		self.assertEqual(s["piece_length_m"], 5.5)
		t = R.bar_totals(r["summary"])
		self.assertEqual((t["new_bars"], t["offcut_bars"], t["pieces"]), (1, 0, 3))
		self.assertEqual(t["waste_percent"], s["waste_percent"])

	def test_a_profile_without_a_bar_length_warns_and_assumes_one(self):
		r = R.plan_bars([dict(piece(1, 1000), profile="Q")], self.profiles, 3, 10, 300)
		self.assertEqual(r["bars"][0]["stock_mm"], 6000)
		self.assertTrue(any("standard bar length" in w for w in r["warnings"]))

	def test_unplaceable_pieces_are_listed_with_the_reason(self):
		r = R.plan_bars([piece(1, 6200, ref="W9", element="Mullion")], self.profiles, 3, 10, 300)
		self.assertEqual(len(r["unplaced"]), 1)
		self.assertTrue(any("W9" in w and "Mullion" in w for w in r["warnings"]))
		self.assertEqual(r["bars"], [])


class TestGlass(unittest.TestCase):
	PANES = [pane(1, 1000, 1500), pane(2, 1000, 1500), pane(3, 800, 2000), pane(4, 600, 600)]

	def inside(self, sheet, trim):
		for q in sheet["pieces"]:
			self.assertGreaterEqual(q["x"], trim - 1e-6)
			self.assertGreaterEqual(q["y"], trim - 1e-6)
			self.assertLessEqual(q["x"] + q["w"], sheet["w"] - trim + 1e-6)
			self.assertLessEqual(q["y"] + q["h"], sheet["h"] - trim + 1e-6)

	def no_overlap(self, sheet):
		ps = sheet["pieces"]
		for i, a in enumerate(ps):
			for b in ps[i + 1:]:
				apart = a["x"] + a["w"] <= b["x"] + 1e-6 or b["x"] + b["w"] <= a["x"] + 1e-6 or a["y"] + a["h"] <= b["y"] + 1e-6 or b["y"] + b["h"] <= a["y"] + 1e-6
				self.assertTrue(apart, (a, b))

	def test_four_panes_fit_one_sheet_with_rotation(self):
		r = R.nest_glass(self.PANES, 3210, 2250, 10, 3, True)
		self.assertEqual(len(r["sheets"]), 1)
		s = r["sheets"][0]
		self.assertEqual(len(s["pieces"]), 4)
		self.assertAlmostEqual(s["used_sqm"], 4.96, places=3)
		self.assertAlmostEqual(s["utilisation_percent"], 68.67, places=1)
		self.inside(s, 10)
		self.no_overlap(s)

	def test_without_rotation_the_same_panes_need_two_sheets(self):
		r = R.nest_glass(self.PANES, 3210, 2250, 10, 3, False)
		self.assertEqual(len(r["sheets"]), 2)
		self.assertFalse(any(q["rotated"] for s in r["sheets"] for q in s["pieces"]))
		for s in r["sheets"]:
			self.inside(s, 10)
			self.no_overlap(s)

	def test_a_pane_too_big_for_the_sheet_is_not_placed(self):
		r = R.nest_glass([pane(1, 3300, 2300), pane(2, 500, 500)], 3210, 2250, 10, 3, True)
		self.assertEqual([p["id"] for p in r["unplaced"]], [1])
		self.assertEqual(len(r["sheets"]), 1)

	def test_a_pane_that_fits_only_when_turned_is_turned(self):
		r = R.nest_glass([pane(1, 2000, 3000)], 3210, 2250, 10, 3, True)
		q = r["sheets"][0]["pieces"][0]
		self.assertTrue(q["rotated"])
		self.assertEqual((q["w"], q["h"]), (3000, 2000))
		self.assertEqual(R.nest_glass([pane(1, 2000, 3000)], 3210, 2250, 10, 3, False)["unplaced"][0]["id"], 1)

	def test_many_panes_never_overlap_or_leave_the_sheet(self):
		panes = [pane(i, 300 + (i * 211) % 900, 400 + (i * 97) % 1100) for i in range(1, 80)]
		r = R.nest_glass(panes, 3210, 2250, 10, 3, True)
		self.assertEqual(sum(len(s["pieces"]) for s in r["sheets"]) + len(r["unplaced"]), len(panes))
		self.assertEqual(r["unplaced"], [])
		for s in r["sheets"]:
			self.inside(s, 10)
			self.no_overlap(s)

	def test_the_gap_between_panes_is_kept(self):
		r = R.nest_glass([pane(1, 1000, 1000), pane(2, 1000, 1000)], 3210, 2250, 10, 20, False)
		xs = sorted(q["x"] for q in r["sheets"][0]["pieces"])
		self.assertEqual(xs[1] - xs[0], 1020)

	def test_plan_glass_numbers_sheets_and_reports_waste(self):
		r = R.plan_glass(self.PANES, {"G": {"w": 3210, "h": 2250}}, 10, 3, True)
		self.assertEqual([s["sheet_no"] for s in r["sheets"]], [1])
		self.assertAlmostEqual(r["summary"][0]["waste_percent"], 31.33, places=1)
		self.assertAlmostEqual(R.glass_waste_percent(r["sheets"], {"G": {"w": 3210, "h": 2250}}), 31.33, places=1)

	def test_a_specification_without_a_sheet_size_warns(self):
		r = R.plan_glass(self.PANES, {}, 10, 3, True)
		self.assertEqual(len(r["unplaced"]), 4)
		self.assertTrue(any("sheet size" in w for w in r["warnings"]))

	def test_oversize_panes_are_explained(self):
		r = R.plan_glass([pane(1, 3300, 2300, ref="W7")], {"G": {"w": 3210, "h": 2250}}, 10, 3, True)
		self.assertEqual(len(r["unplaced"]), 1)
		self.assertTrue(any("W7" in w for w in r["warnings"]))

	def test_svg_has_one_drawing_per_sheet_and_escapes_labels(self):
		r = R.plan_glass([pane(1, 1000, 1000, ref="<b>W1</b>")], {"G": {"w": 3210, "h": 2250}}, 10, 3, True)
		out = R.glass_svg(r["sheets"])
		self.assertEqual(out.count("<svg"), 1)
		self.assertIn("Sheet 1", out)
		self.assertNotIn("<b>W1</b>", out)
		self.assertIn("&lt;b&gt;", out)

	def test_formatting(self):
		self.assertEqual(R.fmt_mm(1200), "1200")
		self.assertEqual(R.fmt_mm(1200.04), "1200")
		self.assertEqual(R.fmt_mm(1200.5), "1200.5")
