# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProductSeries(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _system(self):
		return frappe.get_doc(
			{"doctype": "NXG Product System", "system_name": "_Test Alu Slider", "material_technology": "Aluminium",
			 "product_category": "Window", "operation_type": "Sliding"}
		).insert()

	def test_name_and_fetch(self):
		system = self._system()
		series = frappe.get_doc(
			{"doctype": "NXG Product Series", "product_system": system.name, "series_code": "S1", "series_name": "Series 1",
			 "min_width_mm": 600, "max_width_mm": 3000, "min_height_mm": 600, "max_height_mm": 2400}
		).insert()
		self.assertEqual(series.name, "_Test Alu Slider-S1")
		self.assertEqual(series.material_technology, "Aluminium")
		self.assertEqual(series.check_dimensions(1200, 1200), [])
		self.assertTrue(series.check_dimensions(3500, 1200))

	def test_min_greater_than_max_rejected(self):
		system = self._system()
		series = frappe.get_doc(
			{"doctype": "NXG Product Series", "product_system": system.name, "series_code": "S2", "series_name": "Series 2",
			 "min_width_mm": 3000, "max_width_mm": 600}
		)
		self.assertRaises(frappe.ValidationError, series.insert)
