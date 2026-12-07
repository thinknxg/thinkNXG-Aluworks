# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProductSystem(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _make(self, **kw):
		values = {
			"doctype": "NXG Product System", "system_name": "_Test Alu Slider", "material_technology": "Aluminium",
			"product_category": "Window", "operation_type": "Sliding",
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_engine_key_derived(self):
		self.assertEqual(self._make().insert().engine_key, "aluminium")
		self.assertEqual(
			self._make(system_name="_Test uPVC", material_technology="uPVC").insert().engine_key, "upvc"
		)

	def test_thermal_break_only_aluminium(self):
		doc = self._make(material_technology="uPVC", thermal_break=1)
		self.assertRaises(frappe.ValidationError, doc.insert)
