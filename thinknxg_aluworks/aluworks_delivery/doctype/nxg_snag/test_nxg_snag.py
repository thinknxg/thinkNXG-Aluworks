# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGSnag(IntegrationTestCase):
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

	def _released(self):
		from thinknxg_aluworks.production import service

		order = self._order()
		frappe.db.set_value("Sales Order", order, "docstatus", 1)  # a test shortcut: submitting needs a full accounting setup
		from thinknxg_aluworks.api.production import create_production_order

		doc = frappe.get_doc("NXG Production Order", create_production_order(order))
		service.plan_cutting(doc)
		service.release_to_workshop(doc)
		doc.reload()
		return doc

	def _template(self, stage, system=None, checks=None):
		name = f"_Test {stage} {system or 'ALL'}"
		if frappe.db.exists("NXG QC Template", name):
			frappe.delete_doc("NXG QC Template", name, force=True)
		checks = checks or [
			{"description": "Surface clean", "check_type": "Pass/Fail", "mandatory": 1},
			{"description": "Diagonal", "check_type": "Measurement", "target_value": 2000, "tolerance": 2, "unit": "mm", "mandatory": 1},
		]
		return frappe.get_doc({"doctype": "NXG QC Template", "template_name": name, "stage": stage, "product_system": system, "checks": checks}).insert().name

	def _opening(self, doc):
		return doc.openings[0].project_opening

	def _fill(self, name, ok=True):
		from thinknxg_aluworks.quality import service as quality

		insp = frappe.get_doc("NXG QC Inspection", name)
		for l in insp.lines:
			if l.check_type == "Measurement":
				l.measured_value = l.target_value if ok else l.target_value + 50
			else:
				l.result = "Pass" if ok else "Fail"
		insp.save()
		return quality.complete_inspection(insp)

	def _move(self, doc, stage, supervisor=True):
		from thinknxg_aluworks.production import service

		service.set_stage(doc, "W1", stage, supervisor)
		doc.reload()

	def _ready_and_passed(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._template("Final")
		self._move(doc, "Fabrication")
		self._fill(quality.create_inspection(doc.name, self._opening(doc), "Fabrication"))
		self._move(doc, "Glazing")
		self._move(doc, "Ready")
		self._fill(quality.create_inspection(doc.name, self._opening(doc), "Final"))
		return doc

	def test_trace_follows_an_opening_to_ready(self):
		from thinknxg_aluworks.traceability import service

		doc = self._ready_and_passed()
		t = service.trace(self._opening(doc))
		steps = {s["key"]: s for s in t["steps"]}
		self.assertEqual(steps["enquiry"]["state"], "Done")
		self.assertEqual(steps["configuration"]["state"], "Done")
		self.assertEqual(steps["order"]["name"], doc.sales_order)
		self.assertEqual((steps["production"]["state"], steps["fabrication_qc"]["state"], steps["final_qc"]["state"]), ("Done", "Done", "Done"))
		self.assertEqual(t["waiting_at"], "Dispatch and delivery")

	def test_trace_of_a_fresh_opening_waits_at_configuration_or_quotation(self):
		from thinknxg_aluworks.traceability import service

		opening = frappe.get_all("NXG Project Opening", filters={"enquiry": self.enquiry}, pluck="name")[0]
		t = service.trace(opening)
		self.assertEqual(t["steps"][0]["state"], "Done")
		self.assertNotEqual(t["waiting_at"], "Complete")

	def test_openings_of_a_sales_order(self):
		from thinknxg_aluworks.traceability import service

		doc = self._released()
		self.assertEqual(service.openings_for(sales_order=doc.sales_order), [self._opening(doc)])

	def test_the_whitelisted_trace_checks_permission(self):
		from thinknxg_aluworks.api.traceability import opening_trace

		doc = self._released()
		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, opening_trace, self._opening(doc))
		finally:
			frappe.set_user("Administrator")
