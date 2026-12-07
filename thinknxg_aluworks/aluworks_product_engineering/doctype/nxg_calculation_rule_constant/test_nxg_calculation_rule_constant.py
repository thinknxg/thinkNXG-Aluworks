# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGCalculationRuleConstant(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_placeholder(self):
		self.assertTrue(True)
