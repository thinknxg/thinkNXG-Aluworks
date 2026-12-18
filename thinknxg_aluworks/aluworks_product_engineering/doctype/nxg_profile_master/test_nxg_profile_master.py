# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProfileMaster(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _profile(self, **kw):
		values = {
			"doctype": "NXG Profile Master", "profile_code": "_TP-100", "material_technology": "Aluminium",
			"profile_role": "Frame", "weight_per_metre_kg": 1.2, "standard_length_mm": 6000,
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_weight_per_bar_and_key(self):
		doc = self._profile().insert()
		self.assertAlmostEqual(doc.weight_per_bar_kg, 7.2, places=3)
		self.assertEqual(doc.unique_key, "-|_tp-100|-")

	def test_duplicate_rejected(self):
		self._profile().insert()
		self.assertRaises(frappe.DuplicateEntryError, self._profile().insert)

	def test_aluminium_requires_weight(self):
		self.assertRaises(frappe.ValidationError, self._profile(weight_per_metre_kg=0).insert)

	def test_gulf_extrusions_library_loads_and_is_safe_to_run_again(self):
		from thinknxg_aluworks.setup import gulf_extrusions as G

		first = G.load()
		self.assertEqual(first["created"] + first["skipped"], len(G.read_rows()))
		again = G.load()
		self.assertEqual((again["created"], again["updated"]), (0, 0))
		doc = frappe.get_doc("NXG Profile Master", {"profile_code": "20501", "brand": G.BRAND})
		self.assertEqual((doc.material_technology, doc.standard_length_mm, doc.weight_per_metre_kg), ("Aluminium", 6000, 2.488))
		self.assertAlmostEqual(doc.weight_per_bar_kg, 14.928, places=3)

	def test_gulf_extrusions_load_keeps_what_you_edited(self):
		from thinknxg_aluworks.setup import gulf_extrusions as G

		G.load()
		name = frappe.db.get_value("NXG Profile Master", {"profile_code": "20501", "brand": G.BRAND})
		frappe.db.set_value("NXG Profile Master", name, {"profile_role": "Mullion", "purchase_rate_per_kg": 12.5})
		G.load()
		self.assertEqual(frappe.db.get_value("NXG Profile Master", name, "profile_role"), "Mullion")
		G.load(overwrite=1)  # an explicit overwrite restores the catalogue values
		self.assertNotEqual(frappe.db.get_value("NXG Profile Master", name, "profile_role"), "Mullion")

	def test_cost_fields_are_permlevel_1(self):
		meta = frappe.get_meta("NXG Profile Master")
		self.assertEqual(meta.get_field("purchase_rate_per_kg").permlevel, 1)
		self.assertEqual(meta.get_field("purchase_rate_per_metre").permlevel, 1)
