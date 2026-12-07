# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProjectOpening(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_area_and_key_derived(self):
		enq = frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": frappe.defaults.get_defaults().company, "customer_name": "_Test C",
				"mobile_no": "+96890000003", "project_name": "_Test P", "project_type": "Residential", "material_type": "uPVC",
			}
		).insert()
		doc = frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": enq.name, "opening_ref": "W9", "floor": "G", "product_category": "Window", "width_mm": 1000, "height_mm": 1000}
		).insert()
		self.assertEqual(doc.area_sqm, 1.0)
		self.assertTrue(doc.opening_key.startswith(enq.name.lower()))

	def test_lintel_must_be_above_sill(self):
		doc = frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": "X", "opening_ref": "W1", "floor": "1", "product_category": "Window",
			 "width_mm": 1000, "height_mm": 1000, "sill_level_mm": 900, "lintel_level_mm": 800}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)
