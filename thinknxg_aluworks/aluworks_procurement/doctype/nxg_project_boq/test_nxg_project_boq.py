# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProjectBOQ(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def setUp(self):
		from thinknxg_aluworks.api.estimation import approve_estimate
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
		from thinknxg_aluworks.api.configurator import approve_configuration

		cfg = frappe.get_doc(
			{"doctype": "NXG Product Configuration", "project_opening": opening, "product_system": "SAMPLE Aluminium Sliding Window",
			 "product_series": "SAMPLE Aluminium Sliding Window-S1", "layout_template": "2 Panel Sliding", "glass_specification": "SAMPLE 6mm Clear"}
		).insert()
		approve_configuration(cfg.name)
		self.estimate = frappe.get_doc({"doctype": "NXG Estimate", "enquiry": self.enquiry, "cost_sheet": sheet}).insert()
		approve_estimate(self.estimate.name)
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

	def _requirement(self, submit_order=True):
		from thinknxg_aluworks.api.procurement import create_requirement

		order = self._order()
		if submit_order:
			frappe.db.set_value("Sales Order", order, "docstatus", 1)  # a test shortcut: submitting needs a full accounting setup
		doc = frappe.get_doc("NXG Material Requirement", create_requirement(order))
		doc.warehouse = self._warehouse()
		doc.save()
		return doc

	def _set_stock(self, item, qty):
		from erpnext.stock.utils import get_or_make_bin

		frappe.db.set_value("Bin", get_or_make_bin(item, self._warehouse()), "actual_qty", qty)

	def _planned(self, stock=0):
		doc = self._requirement()
		for line in doc.lines:
			if line.status == "Stock" and line.item:
				self._set_stock(line.item, stock)
		doc.plan_materials()
		return doc

	def _boq(self, doc):
		from thinknxg_aluworks.api.boq import create_boq_from_requirement

		return frappe.get_doc("NXG Project BOQ", create_boq_from_requirement(doc.name))

	def test_boq_fetches_only_the_shortage(self):
		req = self._planned()
		short = {r.item: r for r in req.items if r.shortage_qty > 0}
		self.assertTrue(short)
		boq = self._boq(req)
		self.assertEqual(boq.status, "Draft")
		self.assertEqual({r.item_code for r in boq.items}, set(short))
		for row in boq.items:
			self.assertAlmostEqual(row.shortage_qty, short[row.item_code].shortage_qty, places=3)
			self.assertEqual(row.source_type, "Material Requirement")
			self.assertAlmostEqual(row.boq_qty, row.shortage_qty, places=3)
		self.assertEqual(len(boq.sources), len(boq.items))
		self.assertTrue(boq.project)
		self.assertEqual(frappe.db.get_value("Sales Order", boq.sales_order, "project"), boq.project)

	def test_stock_that_covers_an_item_keeps_it_off_the_boq(self):
		req = self._requirement()
		items = [l.item for l in req.lines if l.status == "Stock" and l.item]
		covered = items[0]
		for item in items:
			self._set_stock(item, 100000 if item == covered else 0)
		req.plan_materials()
		boq = self._boq(req)
		self.assertNotIn(covered, {r.item_code for r in boq.items})

	def test_a_requirement_cannot_sit_in_two_open_boqs(self):
		req = self._planned()
		first = self._boq(req)
		second = frappe.get_doc({"doctype": "NXG Project BOQ", "sales_order": req.sales_order, "boq_date": frappe.utils.today()}).insert()
		self.assertRaises(frappe.ValidationError, second.fetch_requirements, [req.name])
		frappe.db.set_value("NXG Project BOQ", first.name, "status", "Cancelled")
		second.reload()
		second.fetch_requirements([req.name])
		self.assertTrue(second.items)

	def test_fetching_twice_does_not_double_the_quantity(self):
		req = self._planned()
		boq = self._boq(req)
		before = [(r.item_code, r.boq_qty) for r in boq.items]
		boq.fetch_requirements([req.name])
		boq.reload()
		self.assertEqual([(r.item_code, r.boq_qty) for r in boq.items], before)
		self.assertEqual(len(boq.sources), len(before))

	def test_manual_rows_extra_quantity_and_rate_source(self):
		req = self._planned()
		boq = self._boq(req)
		row = boq.items[0]
		row.additional_qty = 2
		row.rate = 12.5
		boq.append("items", {"item_code": self._manual_item(), "additional_qty": 3, "rate": 4})
		boq.save()
		boq.reload()
		first, manual = boq.items[0], boq.items[-1]
		self.assertEqual(first.source_type, "Mixed")
		self.assertAlmostEqual(first.boq_qty, first.shortage_qty + 2, places=3)
		self.assertEqual(first.rate_source, "Manual")
		self.assertAlmostEqual(first.amount, first.boq_qty * 12.5, places=2)
		self.assertEqual(manual.source_type, "Manual Addition")
		self.assertEqual(manual.boq_qty, 3)
		self.assertAlmostEqual(boq.total_amount, sum(r.amount for r in boq.items), places=2)

	def _manual_item(self):
		code = "_TST-MANUAL-ITEM"
		if not frappe.db.exists("Item", code):
			frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": code, "item_group": "All Item Groups", "stock_uom": "Nos", "is_stock_item": 1}).insert()
		return code

	def test_a_row_needs_a_quantity_and_one_row_per_item_and_warehouse(self):
		req = self._planned()
		boq = self._boq(req)
		boq.append("items", {"item_code": self._manual_item()})
		self.assertRaises(frappe.ValidationError, boq.save)
		boq.reload()
		item = boq.items[0].item_code
		boq.append("items", {"item_code": item, "additional_qty": 1, "warehouse": boq.items[0].warehouse})
		self.assertRaises(frappe.ValidationError, boq.save)

	def test_rate_comes_from_the_item_in_the_agreed_order(self):
		req = self._planned()
		item = next(r.item for r in req.items if r.shortage_qty > 0)
		frappe.db.set_value("Item", item, {"last_purchase_rate": 0, "valuation_rate": 6})
		boq = self._boq(req)
		row = next(r for r in boq.items if r.item_code == item)
		self.assertEqual((row.rate, row.rate_source), (6, "Valuation Rate"))
		frappe.db.set_value("Item", item, "last_purchase_rate", 8)
		row.rate = 0
		row.rate_source = ""
		boq.save()
		boq.reload()
		row = next(r for r in boq.items if r.item_code == item)
		self.assertEqual((row.rate, row.rate_source), (8, "Last Purchase Rate"))

	def test_refresh_shows_changes_and_never_touches_manual_work(self):
		from thinknxg_aluworks.boq import service

		req = self._planned()
		boq = self._boq(req)
		boq.items[0].additional_qty = 2
		boq.append("items", {"item_code": self._manual_item(), "additional_qty": 3})
		boq.save()
		self.assertEqual(service.refresh_preview(boq), [])
		target = boq.items[0]
		src = next(s for s in boq.sources if s.item_code == target.item_code)
		frappe.db.set_value("NXG Requirement Item", src.requirement_item, "requested_qty", 1)
		diffs = service.refresh_preview(boq)
		self.assertEqual([d["status"] for d in diffs], ["changed"])
		self.assertEqual(diffs[0]["old"] - diffs[0]["new"], 1)
		boq.reload()
		self.assertEqual(boq.items[0].shortage_qty, target.shortage_qty)  # nothing applied yet
		boq.apply_refresh(diffs)
		boq.reload()
		row = boq.items[0]
		self.assertAlmostEqual(row.shortage_qty, target.shortage_qty - 1, places=3)
		self.assertEqual(row.additional_qty, 2)
		self.assertEqual(boq.items[-1].boq_qty, 3)

	def test_refresh_removes_a_row_that_nothing_needs_any_more(self):
		from thinknxg_aluworks.boq import service

		req = self._planned()
		boq = self._boq(req)
		count = len(boq.items)
		row = boq.items[0]
		src = next(s for s in boq.sources if s.item_code == row.item_code)
		frappe.db.set_value("NXG Requirement Item", src.requirement_item, "requested_qty", 10 ** 6)
		boq.apply_refresh(service.refresh_preview(boq))
		boq.reload()
		self.assertEqual(len(boq.items), count - 1)
		self.assertFalse([s for s in boq.sources if s.item_code == row.item_code])

	def test_requirement_cannot_raise_material_requests_once_in_a_boq(self):
		req = self._planned()
		self._boq(req)
		req.reload()
		self.assertRaises(frappe.ValidationError, req.request_materials)

	def test_project_is_created_once_from_the_sales_order(self):
		req = self._planned()
		boq = self._boq(req)
		again = frappe.get_doc({"doctype": "NXG Project BOQ", "sales_order": req.sales_order}).insert()
		self.assertEqual(again.project, boq.project)
		self.assertEqual(frappe.db.count("Project", {"sales_order": req.sales_order}), 1)

	def _approved(self, stock=0):
		req = self._planned(stock)
		boq = self._boq(req)
		for row in boq.items:
			row.rate = 10
		boq.save()
		boq.submit_review()
		boq.send_approval()
		boq.approve()
		boq.reload()
		return req, boq

	def _as(self, roles):
		"""Act as someone holding exactly these roles (the role check reads service.user_roles)."""
		from unittest import mock

		patcher = mock.patch("thinknxg_aluworks.boq.service.user_roles", return_value=list(roles))
		patcher.start()
		self.addCleanup(patcher.stop)

	def tearDown(self):
		frappe.db.rollback()

	def test_workflow_runs_in_order_and_records_people(self):
		req = self._planned()
		boq = self._boq(req)
		self.assertRaises(frappe.ValidationError, boq.approve)
		boq.submit_review()
		self.assertEqual(boq.status, "Pending Review")
		self.assertRaises(frappe.ValidationError, boq.send_approval)  # nothing is priced yet, unless the items carry a rate
		for row in boq.items:
			row.rate = 5
		boq.save()
		boq.send_approval()
		boq.approve()
		self.assertEqual(boq.status, "Approved")
		self.assertEqual(boq.approved_by, "Administrator")

	def test_approval_needs_every_item_priced(self):
		req = self._planned()
		boq = self._boq(req)
		boq.items[0].rate = 0
		frappe.db.set_value("Item", boq.items[0].item_code, {"last_purchase_rate": 0, "valuation_rate": 0})
		boq.save()
		boq.reload()
		self.assertGreater(boq.unpriced_items, 0)
		boq.submit_review()
		self.assertRaises(frappe.ValidationError, boq.send_approval)

	def test_rows_are_frozen_after_review_and_revise_reopens_them(self):
		req, boq = self._approved()
		boq.items[0].additional_qty = 5
		self.assertRaises(frappe.ValidationError, boq.save)
		boq.reload()
		self.assertRaises(frappe.ValidationError, boq.revise)  # a reason is needed
		boq.revise("Client added a window")
		self.assertEqual(boq.status, "Draft")
		self.assertEqual(boq.revision_no, 1)
		self.assertEqual(len(boq.revisions), 1)
		boq.items[0].additional_qty = 5
		boq.save()

	def test_reject_needs_a_reason_and_reopens(self):
		req = self._planned()
		boq = self._boq(req)
		boq.submit_review()
		self.assertRaises(frappe.ValidationError, boq.reject)
		boq.reject("Quantities look high")
		self.assertEqual(boq.status, "Rejected")
		boq.reopen()
		self.assertEqual(boq.status, "Draft")

	def test_a_designer_cannot_approve_and_a_purchase_manager_is_limited(self):
		req = self._planned()
		boq = self._boq(req)
		for row in boq.items:
			row.rate = 10
		boq.save()
		boq.submit_review()
		boq.send_approval()
		boq.reload()
		self._as(["Design Engineer"])
		self.assertRaises(frappe.ValidationError, boq.approve)
		self._as(["Purchase Manager"])
		self.assertRaises(frappe.ValidationError, boq.approve)  # no limit set
		frappe.db.set_single_value("NXG Aluworks Settings", "boq_purchase_approval_limit", boq.total_amount + 1)
		boq.approve()
		self.assertEqual(boq.status, "Approved")

	def test_material_request_is_created_from_an_approved_boq_only(self):
		req, boq = self._approved()
		name = boq.create_material_request()
		mr = frappe.get_doc("Material Request", name)
		self.assertEqual(mr.docstatus, 0)
		self.assertEqual(mr.nxg_boq, boq.name)
		self.assertEqual(len(mr.items), len(boq.items))
		self.assertTrue(all(i.nxg_boq_item and i.project == boq.project for i in mr.items))
		boq.reload()
		self.assertEqual(boq.status, "Material Request Created")
		for row, item in zip(boq.items, mr.items):
			self.assertAlmostEqual(row.requested_qty, row.boq_qty, places=3)
			self.assertEqual(row.last_material_request, name)
			self.assertEqual(row.procurement_status, "Requested")
			self.assertAlmostEqual(item.qty, row.boq_qty, places=3)

	def test_a_second_click_creates_nothing_and_a_cancelled_request_frees_the_quantity(self):
		req, boq = self._approved()
		first = boq.create_material_request()
		self.assertIsNone(boq.create_material_request())
		self.assertEqual(frappe.db.count("Material Request", {"nxg_boq": boq.name}), 1)
		# a real submit and cancel commit inside ERPNext, which would leak into the other tests; the state it leaves is set directly
		frappe.db.set_value("Material Request", first, "docstatus", 2)
		from thinknxg_aluworks.boq import service

		service.sync_boq(boq.name)
		boq.reload()
		self.assertTrue(all(r.requested_qty == 0 for r in boq.items))
		self.assertTrue(boq.create_material_request())

	def test_a_draft_boq_cannot_raise_material_requests(self):
		boq = self._boq(self._planned())
		self.assertRaises(frappe.ValidationError, boq.create_material_request)

	def test_a_request_cannot_take_more_than_the_boq_quantity(self):
		req, boq = self._approved()
		mr = frappe.get_doc("Material Request", boq.create_material_request())
		mr.items[0].qty = boq.items[0].boq_qty + 1
		self.assertRaises(frappe.ValidationError, mr.save)

	def test_partial_request_when_a_row_was_extended_by_other_requests(self):
		req, boq = self._approved()
		row = boq.items[0]
		first = boq.create_material_request()
		mr = frappe.get_doc("Material Request", first)
		mr.items[0].qty = row.boq_qty / 2
		mr.save()
		boq.reload()
		self.assertAlmostEqual(boq.items[0].requested_qty, row.boq_qty / 2, places=3)
		again = boq.create_material_request()
		second = frappe.get_doc("Material Request", again)
		self.assertEqual(len(second.items), 1)
		self.assertAlmostEqual(second.items[0].qty, row.boq_qty / 2, places=3)

	def test_cancel_and_revise_are_blocked_while_requests_are_live(self):
		req, boq = self._approved()
		boq.create_material_request()
		boq.reload()
		self.assertRaises(frappe.ValidationError, boq.cancel_boq)
		self.assertRaises(frappe.ValidationError, boq.revise, "why")

	def test_cancelling_frees_the_requirement_for_another_boq(self):
		req, boq = self._approved()
		boq.cancel_boq()
		self.assertEqual(boq.status, "Cancelled")
		from thinknxg_aluworks.boq import service

		self.assertNotIn(boq.name, service.active_boqs(req.name))
