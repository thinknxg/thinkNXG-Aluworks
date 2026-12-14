# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGQuotation(IntegrationTestCase):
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

	def test_priced_from_the_approved_estimate(self):
		q = self._quote()
		self.assertEqual(q.status, "Draft")
		self.assertEqual(q.version, 1)
		self.assertEqual(len(q.items), 1)
		self.assertEqual(q.items[0].quantity, 2)
		self.assertAlmostEqual(q.items[0].list_rate, self.estimate.items[0].unit_selling, places=3)
		self.assertAlmostEqual(q.total_list, self.estimate.total_selling, delta=0.01)
		self.assertEqual(q.total_after_discount, q.total_list)
		self.assertFalse(q.approval_required)
		self.assertEqual(q.currency, self.currency)

	def test_an_edited_opening_description_is_kept_and_printed(self):
		q = self._quote()
		self.assertIn("W1", q.items[0].description)
		q.items[0].description = "Sliding window with fly screen, lounge"
		q.save()
		q.reload()
		self.assertEqual(q.items[0].description, "Sliding window with fly screen, lounge")
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Quotation", "html"), {"doc": q})
		self.assertIn("Sliding window with fly screen, lounge", html)

	def test_create_quotation_from_the_estimate_lists_existing_ones_before_another(self):
		from thinknxg_aluworks.api.quotation import create_quotation_from_estimate

		first = create_quotation_from_estimate(self.estimate.name)
		self.assertEqual(first["values"]["enquiry"], self.enquiry)
		self.assertEqual(first["values"]["estimate"], self.estimate.name)
		quote = self._quote()
		again = create_quotation_from_estimate(self.estimate.name)
		self.assertEqual([q["name"] for q in again["existing"]], [quote.name])
		self.assertIn("values", create_quotation_from_estimate(self.estimate.name, another=1))
		self.assertEqual(frappe.db.get_value("NXG Estimate", self.estimate.name, "status"), "Approved")

	def test_discounts_are_applied_and_checked_against_limits(self):
		q = self._quote(additional_discount_percent=2)
		self.assertAlmostEqual(q.additional_discount_amount, q.net_total * 0.02, places=2)
		self.assertFalse(q.approval_required)
		big = self._quote(additional_discount_percent=40)
		self.assertTrue(big.approval_required)
		self.assertIn("discount", big.approval_reason.lower())

	def test_estimate_must_be_the_approved_one(self):
		draft = frappe.copy_doc(self.estimate)
		draft.status = "Draft"
		draft.insert()
		self.assertRaises(frappe.ValidationError, self._quote, estimate=draft.name)

	def _prospect(self):
		prospect = frappe.get_doc({"doctype": "Prospect", "company_name": "_Test Aluworks Prospect", "company": self.company}).insert()
		frappe.db.set_value("NXG Enquiry", self.enquiry, {"customer": None, "prospect": prospect.name})
		return prospect.name

	def _vat_template(self):
		title = "_Test NXG VAT 5%"
		name = frappe.db.get_value("Sales Taxes and Charges Template", {"title": title, "company": self.company})
		if name:
			return name
		account = frappe.db.get_value("Account", {"company": self.company, "account_type": "Tax", "is_group": 0})
		if not account:
			self.skipTest("The test company has no Tax account")
		return frappe.get_doc(
			{"doctype": "Sales Taxes and Charges Template", "title": title, "company": self.company,
			 "taxes": [{"charge_type": "On Net Total", "account_head": account, "description": "VAT 5%", "rate": 5}]}
		).insert().name

	def test_enquiry_with_a_customer_is_quoted_to_the_customer(self):
		q = self._quote()
		self.assertEqual((q.quotation_to, q.party_name, q.customer), ("Customer", self.customer, self.customer))

	def test_enquiry_without_a_customer_is_quoted_to_its_prospect(self):
		prospect = self._prospect()
		q = self._quote()
		self.assertEqual((q.quotation_to, q.party_name), ("Prospect", prospect))
		self.assertFalse(q.customer)

	def test_old_enquiry_without_lead_or_prospect_gets_them_when_quoted(self):
		frappe.db.set_value("NXG Enquiry", self.enquiry, {"customer": None, "lead": None, "prospect": None})
		q = self._quote()
		self.assertEqual(q.quotation_to, "Prospect")
		enquiry = frappe.db.get_value("NXG Enquiry", self.enquiry, ["lead", "prospect"], as_dict=True)
		self.assertTrue(enquiry.lead)
		self.assertEqual(enquiry.prospect, q.party_name)

	def test_prospect_quotation_is_issued_and_accepting_creates_the_customer(self):
		from frappe.utils import add_days, today

		from thinknxg_aluworks.api.quotation import accept_quotation, issue_quotation

		prospect = self._prospect()
		q = self._quote()
		erp = frappe.get_doc("Quotation", issue_quotation(q.name)["erp_quotation"])
		self.assertEqual((erp.quotation_to, erp.party_name), ("Prospect", prospect))
		self.assertFalse(frappe.db.exists("Customer", {"prospect_name": prospect}))
		so = frappe.get_doc("Sales Order", accept_quotation(q.name, add_days(today(), 30))["sales_order"])
		customer = frappe.db.get_value("Customer", {"prospect_name": prospect})
		self.assertTrue(customer)
		self.assertEqual(so.customer, customer)
		self.assertEqual(frappe.db.get_value("NXG Quotation", q.name, "customer"), customer)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "customer"), customer)
		self.assertEqual(so.items[0].nxg_project_opening, q.items[0].project_opening)

	def test_a_later_version_goes_to_the_new_customer(self):
		from frappe.utils import add_days, today

		from thinknxg_aluworks.api.quotation import accept_quotation, issue_quotation

		self._prospect()
		q = self._quote()
		issue_quotation(q.name)
		accept_quotation(q.name, add_days(today(), 30))
		frappe.db.set_value("NXG Enquiry", self.enquiry, "status", "Negotiation")  # a later version needs an open enquiry
		again = self._quote()
		self.assertEqual(again.quotation_to, "Customer")
		self.assertEqual(again.party_name, frappe.db.get_value("NXG Enquiry", self.enquiry, "customer"))

	def test_vat_is_shown_per_line_and_in_total_and_matches_erpnext(self):
		from thinknxg_aluworks.api.quotation import issue_quotation

		template = self._vat_template()
		q = self._quote(additional_discount_percent=2, taxes_and_charges=template)
		self.assertAlmostEqual(q.tax_total, q.total_after_discount * 0.05, delta=0.01)
		self.assertAlmostEqual(q.grand_total, q.total_after_discount + q.tax_total, places=3)
		self.assertEqual(len(q.taxes), 1)
		self.assertAlmostEqual(sum(r.vat_amount for r in q.items), q.tax_total, places=3)
		self.assertAlmostEqual(sum(r.amount_with_vat for r in q.items), q.grand_total, places=3)
		self.assertAlmostEqual(q.items[0].rate_with_vat * q.items[0].quantity, q.items[0].amount_with_vat, delta=0.011)
		erp = frappe.get_doc("Quotation", issue_quotation(q.name)["erp_quotation"])
		self.assertAlmostEqual(erp.total_taxes_and_charges, q.tax_total, delta=0.011)
		self.assertAlmostEqual(erp.grand_total, q.grand_total, delta=0.011)
		self.assertAlmostEqual(frappe.db.get_value("NXG Quotation", q.name, "erp_grand_total"), q.grand_total, delta=0.011)

	def test_a_template_that_includes_tax_in_the_price_is_refused(self):
		template = self._vat_template()
		frappe.db.set_value("Sales Taxes and Charges", {"parent": template}, "included_in_print_rate", 1)
		self.assertRaises(frappe.ValidationError, self._quote, taxes_and_charges=template)

	def test_issue_creates_the_erpnext_quotation(self):
		from thinknxg_aluworks.api.quotation import issue_quotation

		q = self._quote(additional_discount_percent=2)
		out = issue_quotation(q.name)
		self.assertEqual(out["status"], "Issued")
		erp = frappe.get_doc("Quotation", out["erp_quotation"])
		self.assertEqual(erp.docstatus, 1)
		self.assertEqual(erp.party_name, self.customer)
		self.assertEqual(erp.items[0].qty, 2)
		self.assertEqual(erp.items[0].nxg_project_opening, q.items[0].project_opening)
		self.assertEqual(erp.nxg_quotation, q.name)
		self.assertAlmostEqual(erp.total, q.net_total, delta=0.01)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "status"), "Quoted")
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "active_quotation"), q.name)
		locked = frappe.get_doc("NXG Quotation", q.name)
		locked.terms = "x"
		self.assertRaises(frappe.ValidationError, locked.save)

	def test_over_limit_needs_approval_before_issue(self):
		from thinknxg_aluworks.api.quotation import issue_quotation
		from thinknxg_aluworks.workflows.service import apply as workflow

		q = self._quote(additional_discount_percent=40)
		self.assertRaises(frappe.ValidationError, issue_quotation, q.name)
		self.assertEqual(workflow("NXG Quotation", q.name, "Request Approval"), "Pending Approval")
		self.assertEqual(workflow("NXG Quotation", q.name, "Approve"), "Approved")
		self.assertEqual(issue_quotation(q.name)["status"], "Issued")

	def test_a_sales_executive_cannot_approve_and_a_manager_can_send_back(self):
		from thinknxg_aluworks.tests.wf_support import act_as
		from thinknxg_aluworks.workflows.service import apply as workflow

		q = self._quote(additional_discount_percent=40)
		act_as(self, "Sales Executive")
		workflow("NXG Quotation", q.name, "Request Approval")
		self.assertRaises(frappe.ValidationError, workflow, "NXG Quotation", q.name, "Approve")
		act_as(self, "Sales Manager")
		self.assertEqual(workflow("NXG Quotation", q.name, "Send Back"), "Draft")
		workflow("NXG Quotation", q.name, "Request Approval")
		self.assertEqual(workflow("NXG Quotation", q.name, "Approve"), "Approved")
		q.reload()
		self.assertEqual(q.approved_by, frappe.session.user)
		self.assertTrue(frappe.db.exists("Comment", {"reference_doctype": "NXG Quotation", "reference_name": q.name, "comment_type": "Workflow"}))

	def test_a_quotation_within_limits_cannot_ask_for_approval(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		q = self._quote()
		self.assertFalse(q.approval_required)
		self.assertRaises(frappe.ValidationError, workflow, "NXG Quotation", q.name, "Request Approval")

	def test_editing_after_approval_returns_to_draft(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		q = self._quote(additional_discount_percent=40)
		workflow("NXG Quotation", q.name, "Request Approval")
		workflow("NXG Quotation", q.name, "Approve")
		q.reload()
		q.additional_discount_percent = 41
		q.save()
		self.assertEqual(q.status, "Draft")
		self.assertFalse(q.approved_by)

	def test_new_version_supersedes_the_issued_one(self):
		from thinknxg_aluworks.api.quotation import issue_quotation, new_version

		first = self._quote()
		issue_quotation(first.name)
		second = new_version(first.name)
		second.additional_discount_percent = 3
		second.insert()
		self.assertEqual(second.version, 2)
		issue_quotation(second.name)
		self.assertEqual(frappe.db.get_value("NXG Quotation", first.name, "status"), "Superseded")
		self.assertEqual(frappe.db.get_value("Quotation", first.reload().erp_quotation, "docstatus"), 2)

	def test_accept_creates_a_draft_sales_order_per_opening(self):
		from frappe.utils import add_days, today

		from thinknxg_aluworks.api.quotation import accept_quotation, issue_quotation

		q = self._quote()
		issue_quotation(q.name)
		out = accept_quotation(q.name, add_days(today(), 30))
		so = frappe.get_doc("Sales Order", out["sales_order"])
		self.assertEqual(so.docstatus, 0)
		self.assertEqual(len(so.items), 1)
		self.assertEqual(so.items[0].qty, 2)
		self.assertEqual(so.items[0].nxg_project_opening, q.items[0].project_opening)
		self.assertEqual(so.nxg_quotation, q.name)
		self.assertEqual(frappe.db.get_value("NXG Quotation", q.name, "status"), "Accepted")
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "status"), "Won")

	def test_reject_cancels_the_erpnext_quotation(self):
		from thinknxg_aluworks.api.quotation import issue_quotation, reject_quotation

		q = self._quote()
		erp = issue_quotation(q.name)["erp_quotation"]
		reject_quotation(q.name, None, "too expensive")
		self.assertEqual(frappe.db.get_value("NXG Quotation", q.name, "status"), "Rejected")
		self.assertEqual(frappe.db.get_value("Quotation", erp, "docstatus"), 2)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "status"), "Negotiation")

	def test_expired_quotations_are_closed_by_the_daily_job(self):
		from thinknxg_aluworks.api.quotation import issue_quotation
		from thinknxg_aluworks.quotation.expiry import expire_quotations

		q = self._quote()
		issue_quotation(q.name)
		frappe.db.set_value("NXG Quotation", q.name, "valid_till", "2020-01-01")
		self.assertGreaterEqual(expire_quotations(), 1)
		self.assertEqual(frappe.db.get_value("NXG Quotation", q.name, "status"), "Expired")

	def test_register_report_and_costs_hidden_field_levels(self):
		from thinknxg_aluworks.aluworks_quotation.report.nxg_quotation_register.nxg_quotation_register import execute

		q = self._quote()
		data = execute({"enquiry": self.enquiry})[1]
		self.assertEqual([r["name"] for r in data], [q.name])
		meta = frappe.get_meta("NXG Quotation")
		self.assertEqual(meta.get_field("total_cost").permlevel, 1)
		self.assertEqual(meta.get_field("margin_percent").permlevel, 1)
		self.assertTrue(meta.get_field("grand_total"))
		self.assertEqual(meta.get_field("party_name").fieldtype, "Dynamic Link")
		self.assertEqual(frappe.get_meta("NXG Quotation Item").get_field("unit_cost").permlevel, 1)
