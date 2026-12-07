# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGGlassSpecification(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_igu_derivation(self):
		doc = frappe.get_doc(
			{"doctype": "NXG Glass Specification", "spec_name": "_Test IGU", "glass_type": "Double Glazing (IGU)",
			 "composition": "6T+12A+6T", "thickness_mm": 1}
		).insert()
		self.assertEqual(doc.thickness_mm, 24)
		self.assertEqual(doc.pane_count, 2)
		self.assertEqual(doc.weight_kg_per_sqm, 30.0)
		self.assertEqual(doc.is_tempered, 1)

	def test_igu_requires_composition(self):
		doc = frappe.get_doc(
			{"doctype": "NXG Glass Specification", "spec_name": "_Test IGU 2", "glass_type": "Double Glazing (IGU)", "thickness_mm": 24}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_single_clear(self):
		doc = frappe.get_doc(
			{"doctype": "NXG Glass Specification", "spec_name": "_Test 6mm", "glass_type": "Clear", "thickness_mm": 6}
		).insert()
		self.assertEqual(doc.weight_kg_per_sqm, 15.0)
