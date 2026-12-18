import unittest

from thinknxg_aluworks.setup import gulf_layouts_data as L
from thinknxg_aluworks.setup.gulf_rules_data import RULES

PANEL_TYPES = {"Fixed", "Sliding Left", "Sliding Right", "Casement Left", "Casement Right", "Tilt and Turn Left", "Tilt and Turn Right", "Top Hung", "Door Leaf Left", "Door Leaf Right", "Louver"}
CATEGORIES = {"Window", "Door", "Curtain Wall"}


class TestGulfLayouts(unittest.TestCase):
	def test_names_are_unique_and_prefixed(self):
		self.assertEqual(len(L.NAMES), len(set(L.NAMES)))
		self.assertTrue(all(n.startswith("Gulf ") for n in L.NAMES))

	def test_panel_grid_matches_columns_and_rows(self):
		for layout in L.LAYOUTS:
			_n, category, cols, rows, frame, mullion, types, _s = layout
			self.assertEqual(len(types), cols * rows, layout[0])
			self.assertTrue(set(types) <= PANEL_TYPES, layout[0])
			self.assertIn(category, CATEGORIES)
			self.assertGreater(frame, 0)
			self.assertEqual(len(L.panels(layout)), cols * rows)

	def test_every_template_is_covered_by_the_rules_of_each_system_it_lists(self):
		for layout in L.LAYOUTS:
			need = L.needed_elements(layout)
			for system in layout[7]:
				have = {a for a, _c, _l in RULES[system]}
				self.assertTrue(need <= have, f"{layout[0]} needs {sorted(need - have)} on {system}")

	def test_category_matches_the_systems(self):
		category = {"Window": {"Sliding 105/125", "TB 105 Sliding", "Montana TB 120 Sliding", "Hinged 45", "TB 600"},
					"Door": {"Hinged 45 Door", "TB 600 Door"}, "Curtain Wall": {"Vortex 70", "Vortex 70 Kit B", "Curtain Wall 50"}}
		for layout in L.LAYOUTS:
			self.assertTrue(set(layout[7]) <= category[layout[1]], layout[0])

	def test_every_system_has_a_template(self):
		listed = {s for l in L.LAYOUTS for s in l[7]}
		self.assertEqual(listed, set(RULES))
