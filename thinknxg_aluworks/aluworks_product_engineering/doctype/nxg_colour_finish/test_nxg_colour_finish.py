# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGColourFinish(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_create_and_unique(self):
		doc = frappe.get_doc(
			{"doctype": "NXG Colour Finish", "finish_name": "_Test Finish", "finish_type": "Powder Coating"}
		).insert()
		self.assertEqual(doc.applicable_to, "All")
		dup = frappe.get_doc({"doctype": "NXG Colour Finish", "finish_name": "_Test Finish", "finish_type": "Anodizing"})
		self.assertRaises(frappe.DuplicateEntryError, dup.insert)
