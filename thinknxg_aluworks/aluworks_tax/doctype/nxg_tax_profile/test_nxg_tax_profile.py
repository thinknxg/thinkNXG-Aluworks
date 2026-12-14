# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGTaxProfile(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def setUp(self):
		from thinknxg_aluworks.workflows.service import apply as workflow
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		self.company = frappe.defaults.get_defaults().company
		self.currency = frappe.get_cached_value("Company", self.company, "default_currency")
		sheet = frappe.db.get_value("NXG Cost Sheet", {"sheet_name": "SAMPLE Rates", "docstatus": 1})
		self.customer = self._customer()
		self.enquiry = frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": self.company, "customer": self.customer, "customer_name": "_Test Quote Customer",
				"mobile_no": "+96890000021", "project_name": "_Test Quote Project", "project_type": "Residential", "material_type": "Aluminium",
			}
		).insert().name
		opening = frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": self.enquiry, "opening_ref": "W1", "floor": "1", "product_category": "Window",
			 "width_mm": 1800, "height_mm": 1200, "quantity": 2}
		).insert().name
		from thinknxg_aluworks.workflows.service import apply as workflow

		cfg = frappe.get_doc(
			{"doctype": "NXG Product Configuration", "project_opening": opening, "product_system": "SAMPLE Aluminium Sliding Window",
			 "product_series": "SAMPLE Aluminium Sliding Window-S1", "layout_template": "2 Panel Sliding", "glass_specification": "SAMPLE 6mm Clear"}
		).insert()
		workflow("NXG Product Configuration", cfg.name, "Approve")
		self.estimate = frappe.get_doc({"doctype": "NXG Estimate", "enquiry": self.enquiry, "cost_sheet": sheet}).insert()
		workflow("NXG Estimate", self.estimate.name, "Approve")
		if not frappe.db.exists("Price List", {"selling": 1, "enabled": 1, "currency": self.currency}):
			frappe.get_doc({"doctype": "Price List", "price_list_name": "_Test NXG Selling", "currency": self.currency, "selling": 1, "enabled": 1}).insert()

	def _customer(self):
		group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value("Customer Group", {"is_group": 0})
		territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value("Territory", {"is_group": 0})
		return frappe.get_doc({"doctype": "Customer", "customer_name": "_Test Quote Customer", "customer_group": group, "territory": territory}).insert().name

	def _quote(self, **kw):
		values = {"doctype": "NXG Quotation", "enquiry": self.enquiry, "estimate": self.estimate.name}
		values.update(kw)
		return frappe.get_doc(values).insert()

	def _stock_items(self):
		"""Give every profile, hardware and glass of the approved configuration its own stock Item (profiles in bars)."""
		from erpnext.stock.utils import get_or_make_bin  # noqa: F401  (checks the import path used below)

		cfg = frappe.db.get_value("NXG Product Configuration", {"project_opening": ["in", frappe.get_all("NXG Project Opening", filters={"enquiry": self.enquiry}, pluck="name")], "status": "Approved"}, ["name", "glass_specification"], as_dict=True)
		comps = frappe.get_all("NXG Configuration Component", filters={"parent": cfg.name, "parenttype": "NXG Product Configuration"}, fields=["profile", "hardware"])
		made = []

		def item(code, uom):
			if not frappe.db.exists("Item", code):
				frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": code, "item_group": "All Item Groups", "stock_uom": uom, "is_stock_item": 1}).insert()
			made.append(code)
			return code

		for name in {c.profile for c in comps if c.profile}:
			frappe.db.set_value("NXG Profile Master", name, "item", item("_TST-PRF-" + name, "Nos"))
		for name in {c.hardware for c in comps if c.hardware}:
			frappe.db.set_value("NXG Hardware Master", name, "item", item("_TST-HW-" + name, "Nos"))
		if cfg.glass_specification:
			frappe.db.set_value("NXG Glass Specification", cfg.glass_specification, "item", item("_TST-GL-" + cfg.glass_specification, "Square Meter"))
		return made

	def _warehouse(self):
		return frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 0})

	def _order(self):
		from frappe.utils import add_days, today

		from thinknxg_aluworks.api.quotation import accept_quotation, issue_quotation

		self._stock_items()
		q = self._quote()
		issue_quotation(q.name)
		order = accept_quotation(q.name, add_days(today(), 45))["sales_order"]
		return order

	def _company(self):
		return frappe.defaults.get_defaults().company

	def test_setup_creates_profile_accounts_and_templates(self):
		from thinknxg_aluworks.tax import service

		company = self._company()
		out = service.setup_company(company, "Oman")
		prof = frappe.get_doc("NXG Tax Profile", company)
		self.assertEqual((prof.country, prof.vat_rate, prof.einvoice_scheme), ("Oman", 5, "Oman Fawtara"))
		for field in ("sales_template", "zero_rated_template", "exempt_template", "purchase_template", "output_account", "input_account"):
			self.assertTrue(prof.get(field), field)
		std = frappe.get_doc("Sales Taxes and Charges Template", prof.sales_template)
		self.assertEqual((std.taxes[0].rate, std.taxes[0].charge_type, std.taxes[0].account_head), (5, "On Net Total", prof.output_account))
		self.assertEqual(frappe.get_doc("Sales Taxes and Charges Template", prof.zero_rated_template).taxes[0].rate, 0)
		self.assertIsInstance(out["created"], list)

	def test_setup_twice_creates_nothing_new(self):
		from thinknxg_aluworks.tax import service

		company = self._company()
		service.setup_company(company, "United Arab Emirates")
		again = service.setup_company(company, "United Arab Emirates")
		self.assertEqual(again["created"], [])

	def test_unsupported_country_is_refused(self):
		from thinknxg_aluworks.tax import service

		self.assertRaises(frappe.ValidationError, service.setup_company, self._company(), "Qatar")

	def test_bad_rate_is_refused(self):
		from thinknxg_aluworks.tax import service

		self.assertRaises(frappe.ValidationError, service.setup_company, self._company(), "Oman", 150)

	def test_template_for_returns_the_profile_template(self):
		from thinknxg_aluworks.tax import service

		company = self._company()
		service.setup_company(company, "Oman")
		self.assertEqual(service.template_for(company, "sales"), frappe.db.get_value("NXG Tax Profile", company, "sales_template"))

	def test_only_accounts_managers_run_the_set_up(self):
		from thinknxg_aluworks.api.tax import setup_company

		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, setup_company, self._company(), "Oman")
		finally:
			frappe.set_user("Administrator")
