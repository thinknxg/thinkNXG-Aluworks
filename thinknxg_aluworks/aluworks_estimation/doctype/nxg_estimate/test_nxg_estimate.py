# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGEstimate(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def setUp(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		self.company = frappe.defaults.get_defaults().company
		self.sheet = frappe.db.get_value("NXG Cost Sheet", {"sheet_name": "SAMPLE Rates", "docstatus": 1})
		self.assertTrue(self.sheet, "the sample cost sheet needs a default company with a currency")
		self.enquiry = frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": self.company, "customer_name": "_Test Est", "mobile_no": "+96890000011",
				"project_name": "_Test Est Project", "project_type": "Residential", "material_type": "Aluminium",
			}
		).insert().name
		self.opening = self._opening("W1", 1800, 1200)
		self.config = self._approved(self.opening)

	def _opening(self, ref, width, height, quantity=1):
		return frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": self.enquiry, "opening_ref": ref, "floor": "1", "product_category": "Window",
			 "width_mm": width, "height_mm": height, "quantity": quantity}
		).insert().name

	def _approved(self, opening, **kw):
		from thinknxg_aluworks.api.configurator import approve_configuration

		values = {
			"doctype": "NXG Product Configuration", "project_opening": opening, "product_system": "SAMPLE Aluminium Sliding Window",
			"product_series": "SAMPLE Aluminium Sliding Window-S1", "layout_template": "2 Panel Sliding", "glass_specification": "SAMPLE 6mm Clear",
		}
		values.update(kw)
		cfg = frappe.get_doc(values).insert()
		approve_configuration(cfg.name)
		return cfg.name

	def _estimate(self, **kw):
		values = {"doctype": "NXG Estimate", "enquiry": self.enquiry, "cost_sheet": self.sheet}
		values.update(kw)
		return frappe.get_doc(values).insert()

	def _sheet(self, rates, **kw):
		values = {
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test Sheet", "company": self.company,
			"currency": frappe.get_cached_value("Company", self.company, "default_currency"), "valid_from": "2020-01-01", "rates": rates,
			"process_rates": [{"technology": "All", "fabrication_per_sqm": 1, "installation_per_sqm": 1}],
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_estimate_prices_the_openings(self):
		est = self._estimate()
		self.assertEqual(est.status, "Costed")
		self.assertEqual(est.version, 1)
		self.assertEqual(est.unpriced_count, 0)
		self.assertGreater(est.total_selling, est.total_cost)
		self.assertEqual({m.material_kind for m in est.materials}, {"Profile", "Glass", "Hardware"})
		self.assertEqual(est.items[0].configuration, self.config)
		self.assertEqual(est.conversion_rate, 1)
		self.assertEqual(est.overhead_percent, 8)
		self.assertEqual(est.margin_percent, 15)

	def test_opening_quantity_multiplies_totals(self):
		one = self._estimate()
		frappe.db.set_value("NXG Project Opening", self.opening, "quantity", 3)
		three = self._estimate()
		self.assertAlmostEqual(three.total_cost, one.total_cost * 3, delta=0.01)
		self.assertEqual(three.total_units, 3)
		self.assertEqual(three.version, 2)

	def test_missing_rates_keep_the_estimate_in_draft(self):
		from thinknxg_aluworks.api.estimation import approve_estimate

		sheet = self._sheet([]).insert()
		sheet.rates = []
		profile = frappe.db.get_value("NXG Profile Master", {"profile_code": "SAMPLE-AF-100"})
		sheet.append("rates", {"rate_for": "Profile", "profile": profile, "rate_basis": "Per Kg", "rate": 1})
		sheet.save()
		sheet.submit()
		est = self._estimate(cost_sheet=sheet.name)
		self.assertEqual(est.status, "Draft")
		self.assertGreater(est.unpriced_count, 0)
		self.assertTrue(est.warnings)
		self.assertRaises(frappe.ValidationError, approve_estimate, est.name)

	def test_opening_without_approved_configuration_is_unpriced(self):
		self._opening("W2", 1000, 1000)
		est = self._estimate()
		self.assertEqual(est.status, "Draft")
		self.assertTrue(any(i.remarks == "No approved configuration" for i in est.items))

	def test_approve_locks_supersedes_and_links_enquiry(self):
		from thinknxg_aluworks.api.estimation import approve_estimate, new_version

		first = self._estimate()
		approve_estimate(first.name)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "active_estimate"), first.name)
		locked = frappe.get_doc("NXG Estimate", first.name)
		locked.notes = "change"
		self.assertRaises(frappe.ValidationError, locked.save)
		second = new_version(first.name)
		second.insert()
		self.assertEqual(second.version, 2)
		approve_estimate(second.name)
		self.assertEqual(frappe.db.get_value("NXG Estimate", first.name, "status"), "Superseded")
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "active_estimate"), second.name)

	def test_approval_refused_when_configuration_changed(self):
		from thinknxg_aluworks.api.estimation import approve_estimate

		est = self._estimate()
		self._approved(self.opening)
		self.assertRaises(frappe.ValidationError, approve_estimate, est.name)
		est.reload()
		est.save()
		self.assertNotEqual(est.items[0].configuration, self.config)
		approve_estimate(est.name)

	def test_overhead_and_margin_can_be_overridden(self):
		base = self._estimate()
		est = self._estimate(overhead_percent=0, margin_percent=0)
		self.assertEqual(est.total_selling, est.total_cost)
		self.assertLess(est.total_cost, base.total_cost)

	def test_cost_sheet_must_be_submitted_and_same_company(self):
		draft = self._sheet([]).insert()
		self.assertRaises(frappe.ValidationError, self._estimate, cost_sheet=draft.name)

	def test_foreign_currency_sheet_uses_conversion_rate(self):
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if company_currency == "USD":
			self.skipTest("company currency is USD; no foreign currency to test with")
		frappe.db.set_value("Currency", "USD", "enabled", 1)
		base = frappe.get_doc("NXG Cost Sheet", self.sheet)
		copy = frappe.copy_doc(base)
		copy.sheet_name = "_Test USD"
		copy.currency = "USD"
		copy.valid_from = "2020-01-01"
		copy.insert()
		copy.submit()
		est = self._estimate(cost_sheet=copy.name, conversion_rate=0.5)
		ref = self._estimate()
		self.assertEqual(est.conversion_rate, 0.5)
		self.assertAlmostEqual(est.total_cost, ref.total_cost * 0.5, delta=ref.total_cost * 0.01)

	def test_foreign_currency_without_rate_is_an_error(self):
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if company_currency == "USD":
			self.skipTest("company currency is USD")
		frappe.db.set_value("Currency", "USD", "enabled", 1)
		frappe.db.delete("Currency Exchange", {"from_currency": "USD", "to_currency": company_currency})
		copy = frappe.copy_doc(frappe.get_doc("NXG Cost Sheet", self.sheet))
		copy.sheet_name = "_Test USD"
		copy.currency = "USD"
		copy.valid_from = "2020-01-01"
		copy.insert()
		copy.submit()
		self.assertRaises(frappe.ValidationError, self._estimate, cost_sheet=copy.name)

	def test_reports_run(self):
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_bill_of_materials.nxg_estimate_bill_of_materials import execute as bom
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_versions.nxg_estimate_versions import execute as versions

		est = self._estimate()
		columns, data = versions({"enquiry": self.enquiry})[:2]
		self.assertEqual([r["name"] for r in data], [est.name])
		columns, data = bom({"estimate": est.name})[:2]
		self.assertEqual(data[-1]["material_kind"], "Total")
		self.assertEqual(bom({})[1], [])

	def test_default_cost_sheet_and_exchange_helpers(self):
		from thinknxg_aluworks.api.estimation import default_cost_sheet, fetch_conversion_rate

		found = default_cost_sheet(self.company)
		self.assertTrue(found and found["name"])
		self.assertEqual(fetch_conversion_rate(self.sheet)["rate"], 1)
