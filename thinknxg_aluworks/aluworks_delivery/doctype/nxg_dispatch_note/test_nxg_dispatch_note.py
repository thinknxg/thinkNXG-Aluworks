# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGDispatchNote(IntegrationTestCase):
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

	def _note(self, doc, qty=None):
		from thinknxg_aluworks.api.delivery import create_dispatch_note

		name = create_dispatch_note(doc.sales_order)
		note = frappe.get_doc("NXG Dispatch Note", name)
		if qty is not None:
			note.lines[0].quantity = qty
			note.save()
		return note

	def test_note_loads_the_ready_openings(self):
		doc = self._ready_and_passed()
		note = self._note(doc)
		self.assertEqual((note.status, len(note.lines), note.lines[0].quantity), ("Draft", 1, 2))
		self.assertEqual(note.production_order, doc.name)

	def test_nothing_ready_means_no_note_lines(self):
		from thinknxg_aluworks.api.delivery import create_dispatch_note

		doc = self._released()
		self.assertRaises(frappe.ValidationError, create_dispatch_note, doc.sales_order)

	def test_dispatch_needs_a_passed_final_inspection(self):
		from thinknxg_aluworks.delivery import service

		doc = self._released()
		for stage in ("Fabrication", "Glazing", "Ready"):
			settings = frappe.get_doc("NXG Aluworks Settings")
			settings.require_fabrication_qc = 0
			settings.save()
			self._move(doc, stage)
		note = frappe.new_doc("NXG Dispatch Note")
		note.sales_order = doc.sales_order
		note.append("lines", {"project_opening": self._opening(doc), "quantity": 1})
		note.insert()
		self.assertRaises(frappe.ValidationError, service.dispatch, note)

	def test_dispatch_creates_a_draft_delivery_note(self):
		from thinknxg_aluworks.delivery import service

		doc = self._ready_and_passed()
		note = self._note(doc, qty=1)
		service.dispatch(note)
		note.reload()
		self.assertEqual(note.status, "Dispatched")
		dn = frappe.get_doc("Delivery Note", note.delivery_note)
		self.assertEqual(dn.docstatus, 0)
		self.assertEqual(sum(i.qty for i in dn.items), 1)

	def test_partial_then_remaining_then_nothing_left(self):
		from thinknxg_aluworks.delivery import service

		doc = self._ready_and_passed()
		first = self._note(doc, qty=1)
		service.dispatch(first)
		second = self._note(doc)
		self.assertEqual(second.lines[0].quantity, 1)
		second.lines[0].quantity = 2
		self.assertRaises(frappe.ValidationError, second.save)

	def test_deliver_needs_a_receiver(self):
		from thinknxg_aluworks.delivery import service

		doc = self._ready_and_passed()
		note = self._note(doc)
		service.dispatch(note)
		note.reload()
		self.assertRaises(frappe.ValidationError, service.deliver, note, "")
		service.deliver(note, "Site foreman")
		note.reload()
		self.assertEqual((note.status, note.received_by), ("Delivered", "Site foreman"))

	def test_cancel_removes_the_draft_delivery_note(self):
		from thinknxg_aluworks.delivery import service

		doc = self._ready_and_passed()
		note = self._note(doc)
		service.dispatch(note)
		note.reload()
		dn = note.delivery_note
		service.cancel_note(note)
		self.assertFalse(frappe.db.exists("Delivery Note", dn))
		self.assertEqual(note.status, "Cancelled")

	def _delivered(self, doc):
		from thinknxg_aluworks.delivery import service

		note = self._note(doc)
		service.dispatch(note)
		note.reload()
		service.deliver(note, "Foreman")

	def test_installation_needs_delivery(self):
		from thinknxg_aluworks.api.delivery import create_installation_job

		doc = self._ready_and_passed()
		self.assertRaises(frappe.ValidationError, create_installation_job, doc.sales_order)

	def test_installation_runs_through_snagging_to_handover(self):
		from thinknxg_aluworks.api import delivery as api

		doc = self._ready_and_passed()
		self._delivered(doc)
		job = api.create_installation_job(doc.sales_order)
		self.assertEqual(frappe.db.get_value("NXG Installation Job", job, "status"), "Scheduled")
		self.assertEqual(api.set_install_status(job, "W1", "In Progress")["status"], "In Progress")
		r = api.set_install_status(job, "W1", "Installed")
		self.assertEqual((r["status"], r["progress"]), ("Handover Pending", 100))
		snag = api.add_snag(job, "Scratch on frame", "Minor", self._opening(doc))
		self.assertEqual(frappe.db.get_value("NXG Installation Job", job, "status"), "Snagging")
		self.assertRaises(frappe.ValidationError, api.hand_over, job, "Mr Customer")
		api.fix_snag(snag, "Polished")
		self.assertEqual(frappe.db.get_value("NXG Installation Job", job, "status"), "Snagging")
		api.close_snag(snag)
		self.assertEqual(frappe.db.get_value("NXG Installation Job", job, "status"), "Handover Pending")
		self.assertRaises(frappe.ValidationError, api.hand_over, job, "")
		self.assertEqual(api.hand_over(job, "Mr Customer", "All good"), "Completed")

	def test_an_opening_cannot_be_on_two_open_jobs(self):
		from thinknxg_aluworks.api import delivery as api

		doc = self._ready_and_passed()
		self._delivered(doc)
		api.create_installation_job(doc.sales_order)
		self.assertRaises(frappe.ValidationError, api.create_installation_job, doc.sales_order)

	def test_closed_snag_is_final(self):
		from thinknxg_aluworks.api import delivery as api

		doc = self._ready_and_passed()
		self._delivered(doc)
		job = api.create_installation_job(doc.sales_order)
		snag = api.add_snag(job, "Chip", "Major", None)
		api.close_snag(snag)
		self.assertRaises(frappe.ValidationError, api.reopen_snag, snag)

	def test_job_with_started_work_cannot_be_cancelled(self):
		from thinknxg_aluworks.api import delivery as api

		doc = self._ready_and_passed()
		self._delivered(doc)
		job = api.create_installation_job(doc.sales_order)
		api.set_install_status(job, "W1", "In Progress")
		self.assertRaises(frappe.ValidationError, api.cancel_job, job)
		api.set_install_status(job, "W1", "Pending")
		self.assertEqual(api.cancel_job(job), "Cancelled")
