import unittest
from datetime import date

from thinknxg_aluworks.procurement import rules as R


class TestUom(unittest.TestCase):
	def test_kinds(self):
		self.assertEqual(R.uom_kind("Meter"), "m")
		self.assertEqual(R.uom_kind(" Square  Meter "), "m2")
		self.assertEqual(R.uom_kind("Kg"), "kg")
		self.assertEqual(R.uom_kind("Nos"), "unit")
		self.assertEqual(R.uom_kind(None), "unit")

	def test_whole_units(self):
		self.assertTrue(R.is_whole_uom("Nos"))
		self.assertFalse(R.is_whole_uom("Meter"))


class TestStockQuantity(unittest.TestCase):
	def test_profile_in_metres(self):
		self.assertEqual(R.stock_quantity("Profile", 0, 12.3456, "Meter"), (12.346, ""))

	def test_profile_in_bars(self):
		q, p = R.stock_quantity("Profile", 0, 9.0, "Nos", bar_length_mm=6000)
		self.assertEqual((q, p), (1.5, ""))

	def test_profile_in_kilograms_needs_weight(self):
		self.assertEqual(R.stock_quantity("Profile", 0, 10.0, "Kg", weight_per_metre_kg=1.2), (12.0, ""))
		self.assertTrue(R.stock_quantity("Profile", 0, 10.0, "Kg")[1])

	def test_profile_without_a_bar_length(self):
		self.assertTrue(R.stock_quantity("Profile", 0, 10.0, "Nos", bar_length_mm=0)[1])

	def test_profile_cannot_be_stocked_in_m2(self):
		self.assertTrue(R.stock_quantity("Profile", 0, 10.0, "Square Meter")[1])

	def test_glass_must_be_in_m2(self):
		self.assertEqual(R.stock_quantity("Glass", 3.456, 0, "Square Meter"), (3.456, ""))
		self.assertTrue(R.stock_quantity("Glass", 3.0, 0, "Nos")[1])

	def test_hardware_is_counted(self):
		self.assertEqual(R.stock_quantity("Hardware", 4, 0, "Nos"), (4.0, ""))


INFO = {
	"ref_item": {("Profile", "P1"): "ITEM-P1", ("Hardware", "H1"): "ITEM-H1", ("Glass", "G1"): "ITEM-G1", ("Profile", "P2"): None},
	"items": {"ITEM-P1": {"uom": "Nos"}, "ITEM-H1": {"uom": "Nos"}, "ITEM-G1": {"uom": "Square Meter"}, "ACC": {"uom": "Nos"}, "OFF": {"uom": "Nos", "disabled": 1}},
	"profiles": {"P1": {"bar_mm": 6000, "weight": 1.0}},
}


def opening(ref, qty, lines):
	return {"project_opening": "OP-" + ref, "opening_ref": ref, "location": "L1", "quantity": qty, "lines": lines}


P1 = {"material_kind": "Profile", "profile": "P1", "description": "P1", "gross_length_m": 6.0, "quantity": 6.0}
H1 = {"material_kind": "Hardware", "hardware": "H1", "description": "H1", "quantity": 2}
G1 = {"material_kind": "Glass", "glass_specification": "G1", "description": "G1", "quantity": 1.5}


class TestBuildLines(unittest.TestCase):
	def test_lines_are_per_opening_and_scaled_by_quantity(self):
		lines = R.build_lines([opening("W1", 2, [P1, H1, G1]), opening("W2", 1, [P1])], INFO)
		self.assertEqual([(l["opening_ref"], l["material_kind"], l["quantity"]) for l in lines],
						 [("W1", "Profile", 2.0), ("W1", "Hardware", 4.0), ("W1", "Glass", 3.0), ("W2", "Profile", 1.0)])
		self.assertEqual(lines[0]["basis_quantity"], 12.0)
		self.assertEqual(lines[0]["basis_unit"], "m")
		self.assertTrue(all(l["status"] == "Stock" for l in lines))

	def test_finish_is_a_service(self):
		lines = R.build_lines([opening("W1", 1, [{"material_kind": "Finish", "colour_finish": "RAL", "description": "Finish", "quantity": 5, "gross_length_m": 5}])], INFO)
		self.assertEqual(lines[0]["status"], "Service")
		self.assertIsNone(lines[0]["item"])

	def test_missing_item_is_flagged_not_dropped(self):
		lines = R.build_lines([opening("W1", 1, [dict(P1, profile="P2")])], INFO)
		self.assertEqual(lines[0]["status"], "No Item")

	def test_accessory_uses_its_own_item(self):
		lines = R.build_lines([opening("W1", 1, [{"material_kind": "Accessory", "item": "ACC", "description": "Screw", "quantity": 8}])], INFO)
		self.assertEqual((lines[0]["item"], lines[0]["quantity"]), ("ACC", 8.0))

	def test_disabled_and_unknown_items_are_problems(self):
		lines = R.build_lines([opening("W1", 1, [{"material_kind": "Accessory", "item": "OFF", "quantity": 1}, {"material_kind": "Accessory", "item": "NOPE", "quantity": 1}])], INFO)
		self.assertEqual([l["status"] for l in lines], ["Problem", "Problem"])

	def test_zero_quantity_is_skipped(self):
		self.assertEqual(R.build_lines([opening("W1", 0, [H1])], INFO)[0]["status"], "Skipped")


class TestSummary(unittest.TestCase):
	def test_bars_round_up_over_all_openings(self):
		lines = R.build_lines([opening("W1", 1, [P1]), opening("W2", 1, [dict(P1, gross_length_m=3.0)])], INFO)
		s = R.summarize(lines)
		self.assertEqual(s, [{"item": "ITEM-P1", "uom": "Nos", "required_qty": 2.0, "raw_qty": 1.5}])  # 1.0 + 0.5 bars -> 2

	def test_metres_do_not_round_up(self):
		info = dict(INFO, items={"ITEM-P1": {"uom": "Meter"}})
		s = R.summarize(R.build_lines([opening("W1", 1, [dict(P1, gross_length_m=6.1234)])], info))
		self.assertEqual(s[0]["required_qty"], 6.123)

	def test_only_stock_lines_count(self):
		self.assertEqual(R.summarize([{"status": "Service", "item": None, "quantity": 5}]), [])


class TestAllocate(unittest.TestCase):
	LINES = [{"id": "a", "item": "X", "quantity": 5, "reserved": 0}, {"id": "b", "item": "X", "quantity": 5, "reserved": 0}, {"id": "c", "item": "Y", "quantity": 2, "reserved": 0}]

	def test_first_lines_are_served_first(self):
		self.assertEqual(R.allocate(self.LINES, {"X": 7, "Y": 10}), {"a": 5.0, "b": 2.0, "c": 2.0})

	def test_no_free_stock_reserves_nothing(self):
		self.assertEqual(R.allocate(self.LINES, {}), {"a": 0.0, "b": 0.0, "c": 0.0})

	def test_top_up_keeps_what_is_held(self):
		lines = [{"id": "a", "item": "X", "quantity": 5, "reserved": 3}, {"id": "b", "item": "X", "quantity": 5, "reserved": 0}]
		self.assertEqual(R.allocate(lines, {"X": 3}), {"a": 5.0, "b": 1.0})

	def test_never_takes_more_than_needed(self):
		self.assertEqual(R.allocate([{"id": "a", "item": "X", "quantity": 2, "reserved": 2}], {"X": 100}), {"a": 2.0})

	def test_negative_free_stock_is_nothing(self):
		self.assertEqual(R.allocate(self.LINES[:1], {"X": -3}), {"a": 0.0})


class TestPosition(unittest.TestCase):
	def test_shortage_and_request(self):
		self.assertEqual(R.item_position(10, 4, 0, "Meter"), {"shortage_qty": 6.0, "to_request_qty": 6.0})

	def test_whole_units_round_up(self):
		self.assertEqual(R.item_position(7.3, 2.1, 0, "Nos"), {"shortage_qty": 6.0, "to_request_qty": 6.0})

	def test_earlier_requests_are_not_repeated(self):
		self.assertEqual(R.item_position(10, 4, 6, "Meter"), {"shortage_qty": 6.0, "to_request_qty": 0.0})
		self.assertEqual(R.item_position(10, 6, 6, "Meter")["to_request_qty"], 0.0)

	def test_covered_item_has_no_shortage(self):
		self.assertEqual(R.item_position(5, 5, 0, "Nos"), {"shortage_qty": 0.0, "to_request_qty": 0.0})


class TestEstimateMatch(unittest.TestCase):
	A = [{"material_kind": "Profile", "description": "P1", "quantity": 10.0}]

	def test_equal(self):
		self.assertEqual(R.estimate_differences(self.A, [{"material_kind": "Profile", "description": "P1", "quantity": 10.001}]), [])

	def test_changed_quantity_missing_and_new_lines(self):
		split = [{"material_kind": "Profile", "description": "P1", "quantity": 4.0}, {"material_kind": "Profile", "description": "P1", "quantity": 6.0}]
		self.assertEqual(R.estimate_differences(self.A, split), [])
		out = R.estimate_differences(self.A, [{"material_kind": "Profile", "description": "P1", "quantity": 12.0}, {"material_kind": "Glass", "description": "G", "quantity": 1}])
		self.assertEqual(len(out), 2)
		self.assertTrue(any("estimate 12.0, now 10.0" in x for x in out))
		self.assertTrue(any("no longer produced" in x for x in out))


class TestRequiredBy(unittest.TestCase):
	def test_lead_time_before_delivery(self):
		self.assertEqual(R.required_by(date(2027, 3, 31), 14, date(2027, 1, 1)), date(2027, 3, 17))

	def test_never_in_the_past(self):
		self.assertEqual(R.required_by(date(2027, 1, 5), 14, date(2027, 1, 1)), date(2027, 1, 1))

	def test_no_delivery_date_means_today(self):
		self.assertEqual(R.required_by(None, 14, date(2027, 1, 1)), date(2027, 1, 1))
