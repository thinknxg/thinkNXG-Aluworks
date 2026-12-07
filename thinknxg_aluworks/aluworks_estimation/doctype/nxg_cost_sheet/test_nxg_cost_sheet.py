# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGCostSheet(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _sheet(self, **kw):
		values = {
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test CS", "company": frappe.defaults.get_defaults().company,
			"currency": frappe.get_cached_value("Company", frappe.defaults.get_defaults().company, "default_currency"), "valid_from": "2021-01-01",
			"rates": [{"rate_for": "Glass", "glass_specification": "SAMPLE 6mm Clear", "rate_basis": "Per m2", "rate": 5}],
		}
		values.update(kw)
		return frappe.get_doc(values)

	def setUp(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()

	def test_valid_sheet_saves_and_describes_rows(self):
		doc = self._sheet().insert()
		self.assertEqual(doc.rates[0].rate_description, "SAMPLE 6mm Clear")

	def test_zero_rate_rejected(self):
		doc = self._sheet(rates=[{"rate_for": "Glass", "glass_specification": "SAMPLE 6mm Clear", "rate_basis": "Per m2", "rate": 0}])
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_wrong_basis_rejected(self):
		doc = self._sheet(rates=[{"rate_for": "Glass", "glass_specification": "SAMPLE 6mm Clear", "rate_basis": "Each", "rate": 5}])
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_submit_needs_rates(self):
		doc = self._sheet(rates=[]).insert()
		self.assertRaises(frappe.ValidationError, doc.submit)

	def test_same_company_currency_and_date_cannot_be_submitted_twice(self):
		first = self._sheet().insert()
		first.submit()
		second = self._sheet(sheet_name="_Test CS 2").insert()
		self.assertRaises(frappe.ValidationError, second.submit)

	def test_fill_missing_rates_from_masters(self):
		from thinknxg_aluworks.api.estimation import fill_missing_rates

		frappe.db.set_value("NXG Glass Specification", "SAMPLE 6mm Toughened", "purchase_rate_per_sqm", 8.5)
		doc = self._sheet().insert()
		out = fill_missing_rates(doc.name)
		self.assertGreaterEqual(out["added"], 1)
		doc.reload()
		self.assertIn("SAMPLE 6mm Toughened", [r.glass_specification for r in doc.rates])
		self.assertEqual(fill_missing_rates(doc.name)["added"], 0)

	def test_sample_sheet_loaded_once(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_cost_sheet

		load_sample_cost_sheet()
		self.assertEqual(load_sample_cost_sheet(), 0)
