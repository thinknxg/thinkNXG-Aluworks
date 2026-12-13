# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGBudgetRevisionRequest(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_see_the_project_boq_tests(self):
		self.assertTrue(True)
