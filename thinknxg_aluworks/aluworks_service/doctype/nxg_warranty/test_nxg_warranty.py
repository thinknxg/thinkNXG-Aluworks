# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGWarranty(IntegrationTestCase):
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

	def _terms(self, **kw):
		values = {"doctype": "NXG Warranty Terms", "terms_name": "_Test Terms", "frame_years": 10, "glass_years": 5, "hardware_years": 2, "finish_years": 10, "installation_years": 1}
		values.update(kw)
		if frappe.db.exists("NXG Warranty Terms", values["terms_name"]):
			frappe.delete_doc("NXG Warranty Terms", values["terms_name"], force=True)
		return frappe.get_doc(values).insert().name

	def _handed_over_job(self):
		from thinknxg_aluworks.api import delivery as api
		from thinknxg_aluworks.delivery import service

		doc = self._ready_and_passed()
		note = frappe.get_doc("NXG Dispatch Note", api.create_dispatch_note(doc.sales_order))
		service.dispatch(note)
		note.reload()
		service.deliver(note, "Foreman")
		job = api.create_installation_job(doc.sales_order)
		api.set_install_status(job, "W1", "Installed")
		api.hand_over(job, "Mr Customer")
		return frappe.get_doc("NXG Installation Job", job)

	def _warranty(self):
		self._terms()
		job = self._handed_over_job()
		return frappe.get_doc("NXG Warranty", frappe.db.get_value("NXG Warranty", {"installation_job": job.name}))

	def _item(self):
		code = "_TST-SERVICE"
		if not frappe.db.exists("Item", code):
			frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": code, "item_group": "All Item Groups", "stock_uom": "Nos", "is_stock_item": 0}).insert()
		settings = frappe.get_doc("NXG Aluworks Settings")
		settings.service_item = code
		settings.save()
		return code

	def test_handover_issues_a_warranty_per_opening(self):
		from frappe.utils import getdate

		w = self._warranty()
		self.assertEqual((w.status, w.opening_ref), ("Active", "W1"))
		self.assertEqual(w.start_date, getdate(frappe.db.get_value("NXG Installation Job", w.installation_job, "handed_over_on")))
		self.assertIsNotNone(w.frame_until)
		self.assertGreater(w.frame_until, w.glass_until)
		self.assertEqual(w.last_cover_date, w.frame_until)

	def test_issuing_twice_makes_no_duplicates(self):
		from thinknxg_aluworks.aftersales import service

		w = self._warranty()
		job = frappe.get_doc("NXG Installation Job", w.installation_job)
		self.assertEqual(service.issue_for_job(job), [])
		self.assertEqual(frappe.db.count("NXG Warranty", {"installation_job": job.name}), 1)

	def test_no_terms_means_no_warranty_but_the_handover_stands(self):
		for t in frappe.get_all("NXG Warranty Terms", pluck="name"):
			frappe.delete_doc("NXG Warranty Terms", t, force=True)
		job = self._handed_over_job()
		self.assertEqual(job.status, "Completed")
		self.assertEqual(frappe.db.count("NXG Warranty", {"installation_job": job.name}), 0)

	def test_terms_need_some_cover(self):
		self.assertRaises(frappe.ValidationError, self._terms, frame_years=0, glass_years=0, hardware_years=0, finish_years=0, installation_years=0)

	def test_service_request_in_warranty_is_free(self):
		w = self._warranty()
		req = frappe.get_doc({"doctype": "NXG Service Request", "warranty": w.name, "component": "Glass", "description": "Misted unit"}).insert()
		self.assertEqual((req.verdict, req.chargeable), ("In Warranty", 0))
		self.assertEqual(req.opening_ref, "W1")

	def test_service_request_out_of_warranty_is_chargeable(self):
		from frappe.utils import add_years

		w = self._warranty()
		late = add_years(w.hardware_until, 1)
		req = frappe.get_doc({"doctype": "NXG Service Request", "warranty": w.name, "component": "Hardware", "description": "Handle loose", "reported_on": late}).insert()
		self.assertEqual((req.verdict, req.chargeable), ("Out of Warranty", 1))

	def test_waiving_a_charge_needs_a_reason(self):
		from frappe.utils import add_years

		w = self._warranty()
		late = add_years(w.hardware_until, 1)
		req = frappe.get_doc({"doctype": "NXG Service Request", "warranty": w.name, "component": "Hardware", "description": "Handle", "reported_on": late}).insert()
		req.chargeable = 0
		self.assertRaises(frappe.ValidationError, req.save)
		req.reload()
		req.chargeable = 0
		req.charge_reason = "Goodwill"
		req.save()

	def test_request_lifecycle_and_invoice(self):
		from frappe.utils import add_years

		from thinknxg_aluworks.aftersales import service

		self._item()
		w = self._warranty()
		late = add_years(w.hardware_until, 1)
		req = frappe.get_doc({"doctype": "NXG Service Request", "warranty": w.name, "component": "Hardware", "description": "Handle", "reported_on": late, "charge_amount": 120}).insert()
		self.assertRaises(frappe.ValidationError, service.set_status, req, "Resolved", "Done")
		service.schedule_visit(req, late, "Tech")
		self.assertEqual(req.status, "Scheduled")
		req.visits[0].work_done = "Replaced handle"
		req.save()
		service.set_status(req, "Resolved", "Handle replaced")
		self.assertRaises(frappe.ValidationError, service.set_status, req, "Closed")
		name = service.invoice(req)
		self.assertEqual(frappe.db.get_value("Sales Invoice", name, "nxg_service_request"), req.name)
		self.assertRaises(frappe.ValidationError, service.invoice, req)
		service.set_status(req, "Closed")
		self.assertEqual(req.status, "Closed")

	def test_void_warranty_is_not_covered(self):
		from thinknxg_aluworks.aftersales import service

		w = self._warranty()
		self.assertRaises(frappe.ValidationError, service.void_warranty, w, "")
		service.void_warranty(w, "Customer modified the frame")
		req = frappe.get_doc({"doctype": "NXG Service Request", "warranty": w.name, "component": "Frame", "description": "Bent"}).insert()
		self.assertEqual(req.verdict, "Out of Warranty")

	def test_expiry_job(self):
		from frappe.utils import add_days, today

		from thinknxg_aluworks.aftersales import service

		w = self._warranty()
		frappe.db.set_value("NXG Warranty", w.name, "last_cover_date", add_days(today(), -1))
		service.expire_warranties()
		self.assertEqual(frappe.db.get_value("NXG Warranty", w.name, "status"), "Expired")
