# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGQCInspection(IntegrationTestCase):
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

	def test_inspection_copies_the_template_checks(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		insp = frappe.get_doc("NXG QC Inspection", quality.create_inspection(doc.name, self._opening(doc), "Fabrication"))
		self.assertEqual((insp.status, insp.attempt, insp.stage), ("Open", 1, "Fabrication"))
		self.assertEqual([l.description for l in insp.lines], ["Surface clean", "Diagonal"])

	def test_open_inspection_is_reused(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		a = quality.create_inspection(doc.name, self._opening(doc), "Fabrication")
		self.assertEqual(quality.create_inspection(doc.name, self._opening(doc), "Fabrication"), a)

	def test_no_template_is_refused(self):
		from thinknxg_aluworks.quality import service as quality

		for t in frappe.get_all("NXG QC Template", filters={"stage": "Fabrication"}, pluck="name"):
			frappe.delete_doc("NXG QC Template", t, force=True)
		doc = self._released()
		self._move(doc, "Fabrication")
		self.assertRaises(frappe.ValidationError, quality.create_inspection, doc.name, self._opening(doc), "Fabrication")

	def test_stage_must_be_reached(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self.assertRaises(frappe.ValidationError, quality.create_inspection, doc.name, self._opening(doc), "Fabrication")

	def test_complete_needs_every_mandatory_result(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		insp = frappe.get_doc("NXG QC Inspection", quality.create_inspection(doc.name, self._opening(doc), "Fabrication"))
		self.assertRaises(frappe.ValidationError, quality.complete_inspection, insp)

	def test_pass_and_fail_are_recorded(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		a = quality.create_inspection(doc.name, self._opening(doc), "Fabrication")
		self.assertEqual(self._fill(a, ok=False), "Failed")
		self.assertIn("Surface clean", frappe.db.get_value("NXG QC Inspection", a, "failed_checks"))
		b = quality.create_inspection(doc.name, self._opening(doc), "Fabrication")
		self.assertNotEqual(a, b)
		self.assertEqual(frappe.db.get_value("NXG QC Inspection", b, "attempt"), 2)
		self.assertEqual(self._fill(b), "Passed")

	def test_completed_inspection_cannot_be_edited(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		a = quality.create_inspection(doc.name, self._opening(doc), "Fabrication")
		self._fill(a)
		insp = frappe.get_doc("NXG QC Inspection", a)
		insp.remarks = "changed"
		self.assertRaises(frappe.ValidationError, insp.save)
		self.assertRaises(frappe.ValidationError, insp.delete)

	def test_glazing_needs_a_passed_fabrication_inspection(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Fabrication")
		self._move(doc, "Fabrication")
		self.assertRaises(frappe.ValidationError, self._move, doc, "Glazing")
		self._fill(quality.create_inspection(doc.name, self._opening(doc), "Fabrication"), ok=False)
		self.assertRaises(frappe.ValidationError, self._move, doc, "Glazing")
		self._fill(quality.create_inspection(doc.name, self._opening(doc), "Fabrication"))
		self._move(doc, "Glazing")
		self.assertEqual(doc.openings[0].stage, "Glazing")

	def test_the_gate_can_be_switched_off(self):
		doc = self._released()
		settings = frappe.get_doc("NXG Aluworks Settings")
		settings.require_fabrication_qc = 0
		settings.save()
		self._move(doc, "Fabrication")
		self._move(doc, "Glazing")
		self.assertEqual(doc.openings[0].stage, "Glazing")

	def test_final_inspection_needs_a_ready_opening(self):
		from thinknxg_aluworks.quality import service as quality

		doc = self._released()
		self._template("Final")
		self.assertRaises(frappe.ValidationError, quality.create_inspection, doc.name, self._opening(doc), "Final")
