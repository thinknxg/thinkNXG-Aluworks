# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProjectBOQ(IntegrationTestCase):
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
		self._do(boq, "Send for Review")
		self._do(boq, "Send for Approval")
		self._do(boq, "Approve")
		boq.reload()
		return req, boq

	def _as(self, roles):
		"""Act as a real user holding exactly these roles; the workflow reads the roles of the signed-in user."""
		from thinknxg_aluworks.tests.wf_support import act_as

		act_as(self, *roles)

	def _do(self, doc, action, **values):
		"""Take a workflow action as the signed-in user (values such as a reason are saved first), then reload the document."""
		from thinknxg_aluworks.workflows.service import apply

		apply(doc.doctype, doc.name, action, **values)
		doc.reload()
		return doc.status

	def tearDown(self):
		frappe.db.rollback()

	def test_workflow_runs_in_order_and_records_people(self):
		req = self._planned()
		boq = self._boq(req)
		self.assertRaises(frappe.ValidationError, self._do, boq, "Approve")
		self._do(boq, "Send for Review")
		self.assertEqual(boq.status, "Pending Review")
		self.assertRaises(frappe.ValidationError, self._do, boq, "Send for Approval")  # nothing is priced yet, unless the items carry a rate
		for row in boq.items:
			row.rate = 5
		boq.save()
		self._do(boq, "Send for Approval")
		self._do(boq, "Approve")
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
		self._do(boq, "Send for Review")
		self.assertRaises(frappe.ValidationError, self._do, boq, "Send for Approval")

	def test_rows_are_frozen_after_review_and_revise_reopens_them(self):
		req, boq = self._approved()
		boq.items[0].additional_qty = 5
		self.assertRaises(frappe.ValidationError, boq.save)
		boq.reload()
		self.assertRaises(frappe.ValidationError, self._do, boq, "Revise")  # a reason is needed
		self._do(boq, "Revise", revision_reason="Client added a window")
		self.assertEqual(boq.status, "Draft")
		self.assertEqual(boq.revision_no, 1)
		self.assertEqual(len(boq.revisions), 1)
		boq.items[0].additional_qty = 5
		boq.save()

	def test_reject_needs_a_reason_and_reopens(self):
		req = self._planned()
		boq = self._boq(req)
		self._do(boq, "Send for Review")
		self.assertRaises(frappe.ValidationError, self._do, boq, "Reject")
		self._do(boq, "Reject", rejection_reason="Quantities look high")
		self.assertEqual(boq.status, "Rejected")
		self._do(boq, "Reopen")
		self.assertEqual(boq.status, "Draft")

	def test_a_designer_cannot_approve_and_a_purchase_manager_is_limited(self):
		req = self._planned()
		boq = self._boq(req)
		for row in boq.items:
			row.rate = 10
		boq.save()
		self._do(boq, "Send for Review")
		self._do(boq, "Send for Approval")
		boq.reload()
		self._as(["Design Engineer"])
		self.assertRaises(frappe.ValidationError, self._do, boq, "Approve")
		self._as(["Purchase Manager"])
		self.assertRaises(frappe.ValidationError, self._do, boq, "Approve")  # no limit set
		frappe.db.set_single_value("NXG Aluworks Settings", "boq_purchase_approval_limit", boq.total_amount + 1)
		self._do(boq, "Approve")
		self.assertEqual(boq.status, "Approved")

	def test_every_approval_has_an_active_native_workflow(self):
		from thinknxg_aluworks.workflows import definitions

		for doctype in definitions.WORKFLOWS:
			name = frappe.db.get_value("Workflow", {"document_type": doctype, "is_active": 1}, "name")
			self.assertTrue(name, doctype)
			self.assertEqual(frappe.db.get_value("Workflow", name, "workflow_state_field"), "status")
			self.assertEqual(frappe.db.get_value("Workflow", name, "send_email_alert"), 0)

	def test_the_state_changes_are_recorded_as_workflow_comments_and_people(self):
		req, boq = self._approved()
		comments = frappe.get_all("Comment", filters={"reference_doctype": "NXG Project BOQ", "reference_name": boq.name, "comment_type": "Workflow"}, pluck="content")
		self.assertGreaterEqual(len(comments), 3)
		self.assertTrue(boq.prepared_by and boq.checked_by and boq.approved_by)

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
		self.assertRaises(frappe.ValidationError, self._do, boq, "Cancel")
		self.assertRaises(frappe.ValidationError, self._do, boq, "Revise", revision_reason="why")

	def test_cancelling_frees_the_requirement_for_another_boq(self):
		req, boq = self._approved()
		self._do(boq, "Cancel")
		self.assertEqual(boq.status, "Cancelled")
		from thinknxg_aluworks.boq import service

		self.assertNotIn(boq.name, service.active_boqs(req.name))

	def _budget(self, boq=None):
		from thinknxg_aluworks.api.budget import create_budget_from_boq

		if boq is None:
			_req, boq = self._approved()
		return frappe.get_doc("NXG Project Budget", create_budget_from_boq(boq.name)), boq

	def _budget_as(self, roles):
		from thinknxg_aluworks.tests.wf_support import act_as

		act_as(self, *roles)

	def _do(self, doc, action, **values):
		from thinknxg_aluworks.workflows.service import apply

		apply(doc.doctype, doc.name, action, **values)
		doc.reload()
		return doc.status

	def test_budget_is_built_from_the_approved_boq(self):
		budget, boq = self._budget()
		self.assertEqual(budget.status, "Draft")
		self.assertEqual((budget.project, budget.boq, budget.sales_order, budget.company), (boq.project, boq.name, boq.sales_order, boq.company))
		self.assertTrue(budget.lines)
		boq_lines = [l for l in budget.lines if l.source == "BOQ"]
		self.assertTrue(boq_lines and all(l.budget_head == "Materials" for l in boq_lines))
		self.assertAlmostEqual(sum(l.budget_amount for l in boq_lines), boq.total_amount, places=2)
		est = [l for l in budget.lines if l.source == "Estimate"]
		self.assertAlmostEqual(budget.total_budget, boq.total_amount + sum(l.budget_amount for l in est), places=2)
		self.assertAlmostEqual(budget.total_balance, budget.total_budget, places=2)

	def test_budget_takes_labour_installation_and_transport_from_the_estimate(self):
		budget, boq = self._budget()
		estimate = frappe.get_doc("NXG Estimate", boq.estimate)
		by_desc = {l.description: l for l in budget.lines if l.source == "Estimate"}
		expected = {"Fabrication": estimate.total_fabrication, "Labour": estimate.total_labour, "Installation": estimate.total_installation,
					"Transport": estimate.total_transport, "Overhead": estimate.total_overhead, "Contingency": estimate.total_contingency}
		for description, amount in expected.items():
			if round(amount or 0, 2) > 0:
				self.assertAlmostEqual(by_desc[description].budget_amount, amount, places=2)
			else:
				self.assertNotIn(description, by_desc)
		self.assertTrue(by_desc)
		self.assertEqual(by_desc[next(iter(by_desc))].budget_head in ("Fabrication", "Labour", "Installation", "Transport", "Overheads", "Contingency"), True)

	def test_update_follows_a_changed_estimate(self):
		budget, boq = self._budget()
		frappe.db.set_value("NXG Estimate", boq.estimate, "total_installation", 1234.5)
		budget.update_from_boq()
		budget.reload()
		self.assertEqual([l.budget_amount for l in budget.lines if l.description == "Installation"], [1234.5])

	def test_budget_needs_an_approved_boq(self):
		from thinknxg_aluworks.api.budget import create_budget_from_boq

		draft = self._boq(self._planned())
		self.assertRaises(frappe.ValidationError, create_budget_from_boq, draft.name)

	def test_one_open_budget_per_project(self):
		from thinknxg_aluworks.api.budget import create_budget_from_boq

		req, boq = self._approved()
		create_budget_from_boq(boq.name)
		self.assertRaises(frappe.ValidationError, create_budget_from_boq, boq.name)

	def test_budget_workflow_roles(self):
		budget, _boq = self._budget()
		self._budget_as(["Project Manager"])
		self._do(budget, "Send for Review")
		self.assertRaises(frappe.ValidationError, self._do, budget, "Send for Approval")  # a Project Manager does not send it on
		self._budget_as(["Accounts User"])
		self._do(budget, "Send for Approval")
		self.assertRaises(frappe.ValidationError, self._do, budget, "Approve")
		self._budget_as(["Design Engineer"])
		self.assertRaises((frappe.ValidationError, frappe.PermissionError), self._do, budget, "Approve")  # no access to budgets at all
		self._budget_as(["Management User"])
		self._do(budget, "Approve")
		self.assertEqual(budget.status, "Approved")
		self.assertEqual(budget.approved_by, frappe.session.user)

	def test_budget_lines_freeze_and_revise_logs_the_change(self):
		budget, _boq = self._budget()
		self._do(budget, "Send for Review")
		self._do(budget, "Send for Approval")
		self._do(budget, "Approve")
		budget.lines[0].budget_amount = budget.lines[0].budget_amount + 1
		self.assertRaises(frappe.ValidationError, budget.save)
		budget.reload()
		self.assertRaises(frappe.ValidationError, self._do, budget, "Revise")
		before = budget.total_budget
		self._do(budget, "Revise", revision_reason="Client added a window")
		self.assertEqual((budget.status, budget.revision_no, len(budget.revisions)), ("Draft", 1, 1))
		self.assertEqual(budget.revisions[0].total_before, before)
		budget.lines[0].budget_amount = budget.lines[0].budget_amount + 1
		budget.save()
		self.assertAlmostEqual(budget.total_budget, before + 1, places=2)

	def test_update_from_boq_keeps_manual_lines(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._budget()
		budget_service.ensure_head("Labour", "Labour")
		budget.append("lines", {"budget_head": "Labour", "description": "Site labour", "budget_amount": 500, "source": "Manual"})
		budget.save()
		row = boq.items[0]
		frappe.db.set_value("NXG BOQ Item", row.name, "amount", row.amount + 100)
		changes = budget.update_from_boq()
		budget.reload()
		self.assertTrue(changes)
		self.assertAlmostEqual(sum(l.budget_amount for l in budget.lines if l.source == "BOQ"), boq.total_amount + 100, places=2)
		self.assertEqual([l.budget_amount for l in budget.lines if l.source == "Manual"], [500])
		self.assertEqual(budget.update_from_boq(), [])  # nothing else changed

	def test_balance_is_budget_less_committed_and_actual(self):
		budget, _boq = self._budget()
		line = budget.lines[0]
		line.committed_amount, line.actual_amount = 30, 20
		budget.save()
		self.assertAlmostEqual(budget.lines[0].balance_amount, line.budget_amount - 50, places=2)
		self.assertAlmostEqual(budget.total_committed, 30)
		self.assertAlmostEqual(budget.total_actual, 20)

	def test_negative_and_disabled_heads_are_refused(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, _boq = self._budget()
		budget.lines[0].budget_amount = -1
		self.assertRaises(frappe.ValidationError, budget.save)
		budget.reload()
		budget_service.ensure_head("Closed Head", "Other")
		frappe.db.set_value("NXG Budget Head", "Closed Head", "disabled", 1)
		budget.append("lines", {"budget_head": "Closed Head", "budget_amount": 1})
		self.assertRaises(frappe.ValidationError, budget.save)

	def test_a_closed_budget_frees_the_project_for_a_new_one(self):
		from thinknxg_aluworks.api.budget import create_budget_from_boq

		budget, boq = self._budget()
		self._do(budget, "Send for Review")
		self._do(budget, "Send for Approval")
		self._do(budget, "Approve")
		self._do(budget, "Close")
		self.assertEqual(budget.status, "Closed")
		self.assertTrue(create_budget_from_boq(boq.name))

	def _approved_budget(self, action="Warn"):
		budget, boq = self._budget()
		self._do(budget, "Send for Review")
		self._do(budget, "Send for Approval")
		self._do(budget, "Approve")
		frappe.db.set_value("NXG Project Budget", budget.name, "over_budget_action", action)
		budget.reload()
		return budget, boq

	def _supplier(self):
		name = "_TST Budget Supplier"
		if not frappe.db.exists("Supplier", name):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}) or "All Supplier Groups"}).insert()
		return name

	def _submitted_po(self, boq, fraction=1.0, rate=10):
		"""A Purchase Order against the BOQ's Material Request rows, forced to submitted (a real submit needs a full accounting setup and commits)."""
		mr = frappe.get_doc("Material Request", boq.create_material_request())
		warehouse = mr.items[0].warehouse or self._warehouse()
		po = frappe.get_doc({
			"doctype": "Purchase Order", "supplier": self._supplier(), "company": boq.company, "schedule_date": frappe.utils.add_days(frappe.utils.today(), 10),
			"items": [{"item_code": i.item_code, "qty": i.qty * fraction, "rate": rate, "uom": i.uom, "stock_uom": i.uom, "conversion_factor": 1, "warehouse": warehouse,
					   "schedule_date": frappe.utils.add_days(frappe.utils.today(), 10), "material_request": mr.name, "material_request_item": i.name, "project": boq.project}
					  for i in mr.items],
		})
		po.insert()
		frappe.db.set_value("Purchase Order", po.name, {"docstatus": 1, "status": "To Receive and Bill"})
		frappe.db.sql("update `tabPurchase Order Item` set docstatus = 1, base_net_rate = rate, base_net_amount = amount where parent = %s", po.name)
		return po, mr

	def test_open_orders_are_committed_and_received_value_is_actual(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._approved_budget()
		po, mr = self._submitted_po(boq)
		budget_service.refresh_budget(budget.name)
		budget.reload()
		lines = [l for l in budget.lines if l.source == "BOQ"]
		ordered = sum(i.qty * 10 for i in frappe.get_doc("Purchase Order", po.name).items)
		self.assertAlmostEqual(sum(l.committed_amount for l in lines), ordered, places=2)
		self.assertEqual(sum(l.actual_amount for l in lines), 0)
		self.assertAlmostEqual(budget.total_committed, ordered, places=2)
		# half of the first item arrives: the received value becomes actual and leaves the commitment
		item = frappe.get_doc("Purchase Order", po.name).items[0]
		half = item.qty / 2
		frappe.db.set_value("Purchase Order Item", item.name, "received_qty", half)
		pr = frappe.new_doc("Purchase Receipt")
		pr.update({"supplier": po.supplier, "company": boq.company})
		pr.db_insert()
		frappe.db.sql(
			"""insert into `tabPurchase Receipt Item` (name, parent, parenttype, parentfield, docstatus, item_code, qty, base_net_amount, purchase_order_item, idx)
			   values (%s, %s, 'Purchase Receipt', 'items', 1, %s, %s, %s, %s, 1)""", (frappe.generate_hash(length=10), pr.name, item.item_code, half, half * 10, item.name))
		frappe.db.set_value("Purchase Receipt", pr.name, "docstatus", 1)
		budget_service.refresh_budget(budget.name)
		budget.reload()
		self.assertAlmostEqual(sum(l.actual_amount for l in budget.lines), half * 10, places=2)
		self.assertAlmostEqual(sum(l.committed_amount for l in budget.lines), ordered - half * 10, places=2)
		self.assertAlmostEqual(budget.total_actual, half * 10, places=2)
		self.assertAlmostEqual(budget.total_balance, budget.total_budget - ordered, places=2)

	def test_a_cancelled_order_stops_counting(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._approved_budget()
		po, mr = self._submitted_po(boq)
		budget_service.refresh_budget(budget.name)
		frappe.db.set_value("Purchase Order", po.name, "docstatus", 2)
		budget_service.refresh_budget(budget.name)
		budget.reload()
		self.assertEqual(budget.total_committed, 0)

	def test_requested_material_is_never_a_cost(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._approved_budget()
		boq.create_material_request()
		budget_service.refresh_budget(budget.name)
		budget.reload()
		self.assertEqual((budget.total_committed, budget.total_actual), (0, 0))

	def test_costs_are_only_tracked_on_an_approved_budget(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._budget()
		self.assertFalse(budget_service.refresh_budget(budget.name))
		self.assertRaises(frappe.ValidationError, budget.refresh_costs)

	def test_service_cost_on_a_head_account_is_actual_and_open_orders_are_committed(self):
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._budget()
		account = frappe.db.get_value("Account", {"company": boq.company, "root_type": "Expense", "is_group": 0, "account_type": ["in", ["", None]]}) or frappe.db.get_value(
			"Account", {"company": boq.company, "root_type": "Expense", "is_group": 0})
		budget_service.ensure_head("Installation", "Installation")
		frappe.db.set_value("NXG Budget Head", "Installation", "expense_account", account)
		if not [l for l in budget.lines if l.budget_head == "Installation"]:
			budget.append("lines", {"budget_head": "Installation", "description": "Installation", "budget_amount": 1000, "source": "Manual"})
			budget.save()
		self._do(budget, "Send for Review")
		self._do(budget, "Send for Approval")
		self._do(budget, "Approve")
		gl = frappe.new_doc("GL Entry")
		gl.update({"account": account, "debit": 250, "credit": 0, "project": budget.project, "company": boq.company, "posting_date": frappe.utils.today(), "is_cancelled": 0})
		gl.db_insert()
		other = frappe.new_doc("GL Entry")
		other.update({"account": account, "debit": 999, "credit": 0, "project": None, "company": boq.company, "posting_date": frappe.utils.today(), "is_cancelled": 0})
		other.db_insert()
		budget_service.refresh_budget(budget.name)
		budget.reload()
		lines = [l for l in budget.lines if l.budget_head == "Installation"]
		self.assertAlmostEqual(sum(l.actual_amount for l in lines), 250, places=2)  # another project's cost is not counted
		self.assertTrue(all(l.percent_used >= 0 for l in lines))

	def test_the_order_check_warns_or_blocks_and_a_manager_may_override(self):
		from unittest import mock

		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._approved_budget(action="Block")
		po, mr = self._submitted_po(boq, fraction=1.0, rate=10)
		# the order is already counted; check a second, bigger one against the same head
		frappe.db.set_value("Purchase Order", po.name, "docstatus", 0)
		doc = frappe.get_doc("Purchase Order", po.name)
		for row in doc.items:
			row.base_net_amount = row.qty * 10 ** 6
		with mock.patch("thinknxg_aluworks.budget.service.user_roles", return_value=["Purchase Manager"]):
			self.assertRaises(frappe.ValidationError, budget_service.check_purchase_order, doc)
		with mock.patch("thinknxg_aluworks.budget.service.user_roles", return_value=["Management User"]):
			budget_service.check_purchase_order(doc)
		frappe.db.set_value("NXG Project Budget", budget.name, "over_budget_action", "Warn")
		with mock.patch("thinknxg_aluworks.budget.service.user_roles", return_value=["Purchase Manager"]):
			budget_service.check_purchase_order(doc)

	def test_orders_with_no_budget_are_left_alone(self):
		from thinknxg_aluworks.budget import service as budget_service

		req, boq = self._approved()
		po, mr = self._submitted_po(boq)
		budget_service.check_purchase_order(frappe.get_doc("Purchase Order", po.name))

	def test_boq_procurement_report_lists_the_rows_with_their_progress(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_boq_procurement_status.nxg_boq_procurement_status import execute

		req, boq = self._approved()
		boq.create_material_request()
		columns, rows, _msg, _chart, summary = execute({"boq": boq.name})
		self.assertEqual({r["item_code"] for r in rows}, {r.item_code for r in boq.items})
		self.assertTrue(all(r["procurement_status"] == "Requested" for r in rows))
		self.assertEqual(summary[0]["value"], len(boq.items))
		self.assertEqual(execute({"boq": boq.name, "only_open": 1})[1], rows)
		self.assertEqual(execute({"boq": boq.name, "status": "Completed"})[1], [])

	def test_boq_report_leaves_out_unapproved_boqs(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_boq_procurement_status.nxg_boq_procurement_status import execute

		boq = self._boq(self._planned())
		self.assertEqual(execute({"boq": boq.name})[1], [])

	def test_budget_report_shows_lines_totals_and_alerts(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_vs_actual.nxg_budget_vs_actual import execute

		budget, boq = self._approved_budget()
		line = budget.lines[0]
		frappe.db.set_value("NXG Budget Line", line.name, {"committed_amount": line.budget_amount * 0.9, "percent_used": 90})
		columns, rows, _msg, chart, summary = execute({"project": budget.project})
		self.assertEqual(len(rows), len(budget.lines))
		self.assertEqual(summary[0]["value"], budget.total_budget)
		first = next(r for r in rows if r["description"] == line.description)
		self.assertEqual(first["state"], "Warning")
		self.assertEqual([r["description"] for r in execute({"project": budget.project, "only_alerts": 1})[1]], [line.description])
		self.assertTrue(chart["data"]["labels"])
		self.assertEqual(execute({"project": budget.project, "status": "Closed"})[1], [])

	def test_print_formats_show_the_numbers(self):
		req, boq = self._approved()
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Project BOQ", "html"), {"doc": boq})
		self.assertIn(boq.name, html)
		self.assertIn(boq.items[0].item_code, html)
		self.assertIn("%.2f" % boq.total_amount, html)
		budget, _ = self._budget(boq)
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Project Budget", "html"), {"doc": budget})
		self.assertIn(budget.name, html)
		self.assertIn("%.2f" % budget.total_budget, html)

	def test_dashboard_cards_count_the_right_documents(self):
		for name in ("BOQs Awaiting Approval", "BOQs Ready for Material Request", "Budgets Awaiting Approval", "Approved Budgets"):
			self.assertTrue(frappe.db.exists("Number Card", name), name)
		for name in ("BOQs by Status", "Budgets by Status"):
			self.assertTrue(frappe.db.exists("Dashboard Chart", name), name)
		req, boq = self._approved()
		card = frappe.get_doc("Number Card", "BOQs Ready for Material Request")
		self.assertGreaterEqual(len(frappe.get_all(card.document_type, filters=frappe.parse_json(card.filters_json))), 1)

	def _receive(self, po, boq, fraction):
		"""Receipt of a share of every Purchase Order row, written as submitted rows (a real receipt needs the full stock accounting and commits)."""
		pr = frappe.new_doc("Purchase Receipt")
		pr.update({"supplier": po.supplier, "company": boq.company})
		pr.db_insert()
		for idx, item in enumerate(frappe.get_doc("Purchase Order", po.name).items, 1):
			qty = item.qty * fraction
			frappe.db.set_value("Purchase Order Item", item.name, "received_qty", item.received_qty + qty)
			frappe.db.sql(
				"""insert into `tabPurchase Receipt Item` (name, parent, parenttype, parentfield, docstatus, item_code, qty, base_net_amount, purchase_order_item, idx)
				   values (%s, %s, 'Purchase Receipt', 'items', 1, %s, %s, %s, %s, %s)""", (frappe.generate_hash(length=10), pr.name, item.item_code, qty, qty * item.rate, item.name, idx))
		frappe.db.set_value("Purchase Receipt", pr.name, "docstatus", 1)

	def test_end_to_end_requirement_to_actual_cost(self):
		"""Requirement, BOQ, approval, Material Request, order, two receipts, budget, cost monitoring, reports."""
		from thinknxg_aluworks.aluworks_procurement.report.nxg_boq_procurement_status.nxg_boq_procurement_status import execute as boq_report
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_vs_actual.nxg_budget_vs_actual import execute as budget_report
		from thinknxg_aluworks.boq import service as boq_service
		from thinknxg_aluworks.budget import service as budget_service

		budget, boq = self._approved_budget()
		self.assertEqual(boq.status, "Approved")
		self.assertEqual(budget.status, "Approved")
		po, mr = self._submitted_po(boq, rate=10)
		boq_service.sync_boq(boq.name)
		boq.reload()
		self.assertEqual(boq.status, "Material Request Created")
		ordered = sum(i.qty * 10 for i in frappe.get_doc("Purchase Order", po.name).items)
		budget_service.refresh_budget(budget.name)
		budget.reload()
		self.assertAlmostEqual(budget.total_committed, ordered, places=2)

		self._receive(po, boq, 0.5)
		boq_service.sync_boq(boq.name)
		budget_service.refresh_budget(budget.name)
		boq.reload()
		budget.reload()
		self.assertEqual(boq.status, "Partially Procured")
		self.assertAlmostEqual(budget.total_actual, ordered / 2, places=2)
		self.assertAlmostEqual(budget.total_committed, ordered / 2, places=2)

		self._receive(po, boq, 0.5)
		boq_service.sync_boq(boq.name)
		budget_service.refresh_budget(budget.name)
		boq.reload()
		budget.reload()
		self.assertEqual(boq.status, "Completed", [(r.item_code, r.boq_qty, r.requested_qty, r.ordered_qty, r.received_qty) for r in boq.items])
		self.assertTrue(all(r.procurement_status == "Received" for r in boq.items))
		self.assertAlmostEqual(budget.total_actual, ordered, places=2)
		self.assertAlmostEqual(budget.total_committed, 0, places=2)
		self.assertAlmostEqual(budget.total_balance, budget.total_budget - ordered, places=2)

		rows = boq_report({"boq": boq.name})[1]
		self.assertEqual({r["procurement_status"] for r in rows}, {"Received"})
		self.assertEqual(boq_report({"boq": boq.name, "only_open": 1})[1], [])
		summary = budget_report({"project": budget.project})[4]
		self.assertAlmostEqual(summary[2]["value"], ordered, places=2)
		self.assertAlmostEqual(summary[0]["value"] - summary[1]["value"] - summary[2]["value"], summary[3]["value"], places=2)

	def _vary(self, budget, actual_ratio=0.5, committed_ratio=0.0):
		for l in budget.lines:
			frappe.db.set_value("NXG Budget Line", l.name, {"actual_amount": l.budget_amount * actual_ratio, "committed_amount": l.budget_amount * committed_ratio})
		budget.reload()

	def test_variance_report_compares_revised_budget_with_actual(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_variance.nxg_budget_variance import execute

		budget, boq = self._approved_budget()
		self._vary(budget, 0.5)
		columns, rows, _msg, chart, summary = execute({"project": budget.project})
		(row,) = rows
		self.assertEqual(row["group"], budget.project)
		self.assertAlmostEqual(row["revised_budget"], budget.total_budget, places=1)
		self.assertAlmostEqual(row["actual"], budget.total_budget * 0.5, places=1)
		self.assertAlmostEqual(row["variance"], budget.total_budget * 0.5, places=1)
		self.assertAlmostEqual(row["variance_percent"], 50.0, places=1)
		self.assertEqual(row["original_budget"], row["revised_budget"])
		self.assertEqual(row["approved_changes"], 0)
		self.assertEqual(row["alert"], "On track")
		self.assertTrue(chart["data"]["labels"])

	def test_variance_report_flags_overruns_and_filters_to_them(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_variance.nxg_budget_variance import execute

		budget, boq = self._approved_budget()
		self._vary(budget, 1.2)
		(row,) = execute({"project": budget.project})[1]
		self.assertEqual((row["alert"], row["over_budget"]), ("Over budget", 1))
		self.assertAlmostEqual(row["overrun"], budget.total_budget * 0.2, places=1)
		self.assertLess(row["variance"], 0)
		self.assertEqual(len(execute({"project": budget.project, "only_alerts": 1})[1]), 1)
		self._vary(budget, 0.1)
		self.assertEqual(execute({"project": budget.project, "only_alerts": 1})[1], [])

	def test_variance_report_groups_by_category_and_head(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_variance.nxg_budget_variance import execute

		budget, boq = self._approved_budget()
		self._vary(budget, 0.3)
		by_category = execute({"project": budget.project, "group_by": "Category"})[1]
		self.assertEqual({r["group"] for r in by_category}, {l.category or "Uncategorised" for l in budget.lines})
		self.assertAlmostEqual(sum(r["revised_budget"] for r in by_category), budget.total_budget, places=1)
		by_head = execute({"project": budget.project, "group_by": "Budget Head"})[1]
		self.assertAlmostEqual(sum(r["actual"] for r in by_head), budget.total_budget * 0.3, places=1)
		only = execute({"project": budget.project, "group_by": "Category", "category": "Materials"})[1]
		self.assertTrue(all(r["group"] == "Materials" for r in only))

	def test_variance_report_shows_original_budget_after_a_revision(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_variance.nxg_budget_variance import execute

		budget, boq = self._approved_budget()
		original = budget.total_budget
		frappe.db.set_value("NXG Project Budget", budget.name, "total_budget", original + 100)
		rev = frappe.get_doc({"doctype": "NXG Budget Revision", "parent": budget.name, "parenttype": "NXG Project Budget", "parentfield": "revisions",
							  "revision_no": 1, "total_before": original, "reason": "test", "idx": 1})
		rev.name = frappe.generate_hash(length=10)
		rev.db_insert()
		for l in budget.lines[:1]:
			frappe.db.set_value("NXG Budget Line", l.name, "budget_amount", l.budget_amount + 100)
		(row,) = execute({"project": budget.project})[1]
		self.assertAlmostEqual(row["original_budget"], original, places=1)
		self.assertAlmostEqual(row["approved_changes"], 100, places=1)

	def test_monthly_report_sums_to_the_budget_actual_and_runs_cumulatively(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_monthly_actual.nxg_budget_monthly_actual import execute

		budget, boq = self._approved_budget()
		po, _mr = self._submitted_po(boq, rate=10)
		self._receive(po, boq, 0.5)
		columns, rows, _msg, chart, summary = execute({"project": budget.project})
		self.assertTrue(rows)
		self.assertEqual(rows[-1]["cumulative_actual"], round(sum(r["actual"] for r in rows), 2))
		self.assertEqual(rows[0]["month"], frappe.utils.today()[:7])
		self.assertEqual(execute({"project": budget.project, "from_month": "2999-01"})[1], [])
		self.assertTrue(chart["data"]["labels"])

	def _brev_as(self, roles):
		from thinknxg_aluworks.tests.wf_support import act_as

		act_as(self, *roles)

	def _do(self, doc, action, **values):
		from thinknxg_aluworks.workflows.service import apply

		apply(doc.doctype, doc.name, action, **values)
		doc.reload()
		return doc.status

	def _brev(self, boq, reason="Client changed the glazing"):
		return frappe.get_doc({"doctype": "NXG BOQ Revision Request", "boq": boq.name, "reason": reason}).insert(ignore_permissions=True)

	def _brev_apply(self, rev):
		self._brev_as(["Management User"])
		self._do(rev, "Send for Approval")
		self._do(rev, "Approve")
		frappe.set_user("Administrator")
		return rev

	def test_a_new_revision_lists_every_boq_row_unchanged(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		self.assertEqual((rev.status, rev.revision_no, rev.boq, rev.project), ("Draft", boq.revision_no + 1, boq.name, boq.project))
		self.assertEqual([r.boq_row for r in rev.items], [r.name for r in boq.items])
		self.assertTrue(all(r.change_type == "Unchanged" for r in rev.items))
		self.assertAlmostEqual(rev.previous_total, boq.total_amount, places=2)
		self.assertEqual(rev.net_variation, 0)
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Send for Approval")  # nothing changed

	def test_changes_are_classified_and_priced_on_the_server(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		first = rev.items[0]
		old_qty, old_rate = first.old_qty, first.old_rate
		first.new_qty = old_qty + 4
		first.new_rate = old_rate + 2
		first.new_amount = 1  # a figure typed by the client is ignored
		rev.save()
		row = rev.items[0]
		self.assertEqual(row.change_type, "Modified")
		self.assertAlmostEqual(row.new_amount, round((old_qty + 4) * (old_rate + 2), 2), places=2)
		self.assertAlmostEqual(row.amount_variance, row.new_amount - row.old_amount, places=2)
		self.assertEqual((rev.modified_count, rev.added_count, rev.removed_count), (1, 0, 0))
		self.assertAlmostEqual(rev.revised_total - rev.previous_total, rev.net_variation, places=2)
		self.assertAlmostEqual(rev.variation_percent, round(rev.net_variation / rev.previous_total * 100, 2), places=2)

	def test_applying_a_revision_changes_the_boq_and_keeps_history(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		row = rev.items[0]
		name, old_qty = row.boq_row, row.old_qty
		row.new_qty = old_qty + 5
		row.new_rate = row.old_rate + 1
		rev.save()
		before_total, before_no = boq.total_amount, boq.revision_no
		self._brev_apply(rev)
		boq.reload()
		item = next(r for r in boq.items if r.name == name)
		self.assertEqual((rev.status, boq.status), ("Applied", "Approved"))
		self.assertAlmostEqual(item.boq_qty, old_qty + 5, places=3)
		self.assertAlmostEqual(item.rate, row.old_rate + 1, places=3)
		self.assertEqual((item.revision_request, boq.revision_no), (rev.name, before_no + 1))
		self.assertAlmostEqual(boq.total_amount, rev.revised_total, places=2)
		history = boq.revisions[-1]
		self.assertEqual((history.revision_request, round(history.total_before, 2)), (rev.name, round(before_total, 2)))
		self.assertEqual(rev.revision_no, boq.revision_no)

	def test_an_item_can_be_added_and_the_boq_total_follows(self):
		req, boq = self._approved()
		used = {r.item_code for r in boq.items}
		item = next(i for i in frappe.get_all("Item", filters={"disabled": 0, "is_stock_item": 1}, pluck="name") if i not in used)
		rev = self._brev(boq)
		rev.append("items", {"item_code": item, "new_qty": 3, "new_rate": 7})
		rev.save()
		added = rev.items[-1]
		self.assertEqual((added.change_type, added.old_qty, added.new_amount), ("Added", 0, 21.0))
		self._brev_apply(rev)
		boq.reload()
		row = next(r for r in boq.items if r.item_code == item)
		self.assertEqual((row.boq_qty, row.rate, row.source_type, row.revision_request), (3, 7, "Manual Addition", rev.name))
		self.assertAlmostEqual(boq.total_amount, rev.revised_total, places=2)

	def test_an_item_can_be_removed_when_nothing_is_requested(self):
		req, boq = self._approved()
		if len(boq.items) < 2:
			self.skipTest("needs two rows")
		rev = self._brev(boq)
		gone = rev.items[0]
		name, item = gone.boq_row, gone.item_code
		gone.remove = 1
		rev.save()
		self.assertEqual((rev.items[0].change_type, rev.items[0].new_amount, rev.removed_count), ("Removed", 0, 1))
		self.assertLess(rev.net_variation, 0)
		self._brev_apply(rev)
		boq.reload()
		self.assertNotIn(name, [r.name for r in boq.items])
		self.assertAlmostEqual(boq.total_amount, rev.revised_total, places=2)

	def test_a_row_with_material_requests_cannot_be_removed_but_can_be_reduced(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		row = boq.items[0]
		frappe.db.set_value("NXG BOQ Item", row.name, "requested_qty", 1)
		rev.reload()
		rev.items[0].remove = 1
		with self.assertRaises(frappe.ValidationError):
			rev.save()
		rev.reload()
		rev.items[0].new_qty = max(row.boq_qty / 2, 0.5)
		rev.save()
		self.assertEqual(rev.items[0].change_type, "Modified")
		self.assertLess(rev.items[0].qty_variance, 0)

	def test_reducing_below_the_shortage_lowers_the_shortage_part(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		row = rev.items[0]
		name, target = row.boq_row, round(row.old_qty / 2, 3)
		row.new_qty = target
		rev.save()
		self._brev_apply(rev)
		boq.reload()
		item = next(r for r in boq.items if r.name == name)
		self.assertAlmostEqual(item.boq_qty, target, places=2)
		self.assertEqual(item.additional_qty, 0)

	def test_only_one_revision_is_open_per_boq(self):
		req, boq = self._approved()
		self._brev(boq)
		with self.assertRaises(frappe.ValidationError):
			self._brev(boq)

	def test_a_boq_that_is_not_approved_cannot_be_revised(self):
		req = self._planned()
		boq = self._boq(req)
		with self.assertRaises(frappe.ValidationError):
			self._brev(boq)

	def test_only_management_or_purchase_approve(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		rev.items[0].new_qty = rev.items[0].old_qty + 1
		rev.save()
		self._brev_as(["Project Manager"])
		self._do(rev, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Approve")
		self.assertEqual(rev.status, "Pending Approval")

	def test_a_pending_revision_cannot_be_edited_and_a_rejected_one_can_be_reopened(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		rev.items[0].new_qty = rev.items[0].old_qty + 1
		rev.save()
		self._brev_as(["Management User"])
		self._do(rev, "Send for Approval")
		rev.items[0].new_qty = rev.items[0].old_qty + 9
		with self.assertRaises(frappe.ValidationError):
			rev.save()
		rev.reload()
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Reject", rejection_reason=" ")
		self._do(rev, "Reject", rejection_reason="Not agreed")
		self._do(rev, "Reopen")
		self.assertEqual(rev.status, "Draft")

	def test_a_boq_that_changed_after_preparation_is_not_overwritten(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		rev.items[0].new_qty = rev.items[0].old_qty + 1
		rev.save()
		self._brev_as(["Management User"])
		self._do(rev, "Send for Approval")
		frappe.db.set_value("NXG BOQ Item", rev.items[0].boq_row, "rate", rev.items[0].old_rate + 50)
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Approve")
		self.assertEqual(frappe.db.get_value("NXG BOQ Revision Request", rev.name, "status"), "Pending Approval")

	def test_an_applied_revision_is_part_of_the_history(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		rev.items[0].new_qty = rev.items[0].old_qty + 1
		rev.save()
		self._brev_apply(rev)
		with self.assertRaises(frappe.ValidationError):
			rev.delete()
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Cancel")

	def test_a_revision_books_its_changes_to_an_approved_project_revision(self):
		req, boq = self._approved()
		project_revision = frappe.get_doc({"doctype": "NXG Project Revision", "project": boq.project, "reason": "Balcony door", "revision_type": "Scope Addition"}).insert(ignore_permissions=True)
		rev = self._brev(boq)
		rev.project_revision = project_revision.name
		rev.items[0].new_qty = rev.items[0].old_qty + 2
		with self.assertRaises(frappe.ValidationError):
			rev.save()  # not approved yet
		frappe.db.set_value("NXG Project Revision", project_revision.name, "status", "Approved")
		rev.reload()
		rev.project_revision = project_revision.name
		rev.items[0].new_qty = rev.items[0].old_qty + 2
		rev.save()
		self._brev_apply(rev)
		boq.reload()
		self.assertEqual(boq.items[0].project_revision, project_revision.name)
		self.assertAlmostEqual(frappe.db.get_value("NXG Project Revision", project_revision.name, "material_impact"), rev.net_variation, places=2)
		self.assertFalse(boq.project_revision)  # the BOQ header keeps its own scope

	def _reconcile_row(self, boq, row_name):
		from thinknxg_aluworks.boq import reconcile_service

		return next(r for r in reconcile_service.reconcile_boq(boq.name) if r["boq_row"] == row_name)

	def test_an_increase_shows_as_additional_and_a_request_can_be_raised_for_it(self):
		req, boq = self._approved()
		rev = self._brev(boq)
		row = rev.items[0]
		name, old = row.boq_row, row.old_qty
		row.new_qty = old + 4
		rev.save()
		self._brev_apply(rev)
		boq.reload()
		fig = self._reconcile_row(boq, name)
		self.assertEqual((fig["status"], fig["revision_change"]), ("Additional to Request", 4.0))
		self.assertAlmostEqual(fig["to_request"], old + 4, places=2)  # nothing was requested yet
		self.assertAlmostEqual(next(r for r in boq.items if r.name == name).pending_qty, old + 4, places=2)

	def test_a_reduction_below_what_is_requested_is_reported_and_history_is_untouched(self):
		from unittest import mock

		req, boq = self._approved()
		row = boq.items[0]
		name, qty, rate = row.name, row.boq_qty, row.rate
		rev = self._brev(boq)
		rev.items[0].new_qty = round(qty / 2, 3)
		rev.save()
		self._brev_apply(rev)
		with mock.patch("thinknxg_aluworks.boq.service.counters", return_value=({name: qty}, {name: qty}, {name: 0.0})):
			fig = self._reconcile_row(boq, name)
		self.assertEqual(fig["status"], "Over Ordered")
		self.assertAlmostEqual(fig["over_requested"], qty - round(qty / 2, 3), places=2)
		self.assertAlmostEqual(fig["value_at_risk"], round((qty - round(qty / 2, 3)) * rate, 2), places=2)
		self.assertEqual((fig["requested"], fig["ordered"]), (qty, qty))

	def test_a_removed_item_stays_visible_as_removed(self):
		req, boq = self._approved()
		if len(boq.items) < 2:
			self.skipTest("needs two rows")
		rev = self._brev(boq)
		gone = rev.items[0]
		name, code = gone.boq_row, gone.item_code
		gone.remove = 1
		rev.save()
		self._brev_apply(rev)
		from thinknxg_aluworks.boq import reconcile_service

		rows = [r for r in reconcile_service.reconcile_boq(boq.name) if r["boq_row"] == name]
		self.assertEqual((len(rows), rows[0]["status"], rows[0]["item_code"]), (1, "Removed", code))
		self.assertLess(rows[0]["revision_change"], 0)

	def test_the_preview_shows_the_effect_before_approval_and_changes_nothing(self):
		from unittest import mock

		from thinknxg_aluworks.boq import reconcile_service

		req, boq = self._approved()
		row = boq.items[0]
		name, qty = row.name, row.boq_qty
		rev = self._brev(boq)
		rev.items[0].new_qty = round(qty / 2, 3)
		rev.save()
		with mock.patch("thinknxg_aluworks.boq.service.counters", return_value=({name: qty}, {name: 0.0}, {name: 0.0})):
			fig = next(r for r in reconcile_service.preview(rev.name) if r["boq_row"] == name)
		self.assertEqual(fig["status"], "Over Requested")
		self.assertAlmostEqual(frappe.db.get_value("NXG BOQ Item", name, "boq_qty"), qty, places=3)
		self.assertEqual(frappe.db.get_value("NXG BOQ Revision Request", rev.name, "status"), "Draft")

	def test_consumption_comes_from_issues_to_the_project(self):
		from unittest import mock

		from thinknxg_aluworks.boq import reconcile_service

		req, boq = self._approved()
		code = boq.items[0].item_code
		with mock.patch.object(reconcile_service, "consumed_by_item", return_value={code: 2.0}):
			fig = next(r for r in reconcile_service.reconcile_boq(boq.name) if r["item_code"] == code)
		self.assertEqual(fig["consumed"], 2.0)

	def test_the_variation_report_runs_and_lists_the_revision(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_material_requirement_variation.nxg_material_requirement_variation import execute

		req, boq = self._approved()
		rev = self._brev(boq)
		rev.items[0].new_qty = rev.items[0].old_qty + 3
		rev.save()
		self._brev_apply(rev)
		columns, data, _m, _c, summary = execute({"boq": boq.name})
		self.assertEqual(len(data), len(boq.items))
		self.assertEqual(data[0]["status"], "Additional to Request")
		self.assertEqual(execute({"boq": boq.name, "only_exceptions": 1})[1][0]["boq"], boq.name)
		self.assertTrue(summary)

	def _bev_as(self, roles):
		from thinknxg_aluworks.tests.wf_support import act_as

		act_as(self, *roles)

	def _do(self, doc, action, **values):
		from thinknxg_aluworks.workflows.service import apply

		apply(doc.doctype, doc.name, action, **values)
		doc.reload()
		return doc.status

	def _bev(self, budget, category="Price Escalation", reason="Supplier prices rose"):
		return frappe.get_doc({"doctype": "NXG Budget Revision Request", "budget": budget.name, "reason": reason, "reason_category": category}).insert(ignore_permissions=True)

	def _bev_apply(self, rev):
		self._bev_as(["Management User"])
		self._do(rev, "Send for Approval")
		self._do(rev, "Approve")
		frappe.set_user("Administrator")
		return rev

	def test_a_budget_revision_lists_every_line_unchanged(self):
		budget, boq = self._approved_budget()
		rev = self._bev(budget)
		self.assertEqual((rev.status, rev.revision_no, rev.project), ("Draft", budget.revision_no + 1, budget.project))
		self.assertEqual([r.budget_line for r in rev.lines], [l.name for l in budget.lines])
		self.assertTrue(all(r.change_type == "Unchanged" for r in rev.lines))
		self.assertEqual((rev.revision_type, rev.net_change), ("No Change", 0))
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Send for Approval")

	def test_applying_a_revision_keeps_the_original_and_the_history(self):
		budget, boq = self._approved_budget()
		first_total = budget.total_budget
		rev = self._bev(budget)
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 500
		rev.save()
		self.assertEqual((rev.revision_type, rev.net_change, rev.change_amount if hasattr(rev, "change_amount") else 500), ("Increase", 500, 500))
		self._bev_apply(rev)
		budget.reload()
		self.assertEqual((rev.status, budget.status), ("Applied", "Approved"))
		self.assertAlmostEqual(budget.total_budget, first_total + 500, places=2)
		self.assertEqual((budget.revision_no, budget.revisions[-1].revision_request), (rev.revision_no, rev.name))
		self.assertAlmostEqual(budget.revisions[-1].total_before, first_total, places=2)
		from thinknxg_aluworks.budget import variance
		self.assertAlmostEqual(variance.original_budget(budget.total_budget, [r.as_dict() for r in budget.revisions]), first_total, places=2)
		from thinknxg_aluworks.budget.revision_service import original_by_line
		self.assertAlmostEqual(original_by_line(budget.name)[rev.lines[0].budget_line], rev.lines[0].current_amount, places=2)

	def test_a_head_can_be_added_and_a_reallocation_must_net_zero(self):
		budget, boq = self._approved_budget()
		from thinknxg_aluworks.budget.service import ensure_head

		ensure_head("Labour", "Labour")
		rev = self._bev(budget, "Reallocation")
		rev.lines[0].revised_amount = rev.lines[0].current_amount - 100
		rev.append("lines", {"budget_head": "Labour", "description": "Site labour", "revised_amount": 100})
		rev.save()
		self.assertEqual((rev.revision_type, rev.lines[-1].change_type), ("Reallocation", "Added"))
		self.assertAlmostEqual(budget.total_budget, rev.revised_total, places=2)
		self._bev_apply(rev)
		budget.reload()
		added = next(l for l in budget.lines if l.description == "Site labour")
		self.assertEqual((added.budget_head, added.source, added.budget_amount), ("Labour", "Manual", 100))
		self.assertAlmostEqual(budget.total_budget, rev.revised_total, places=2)

	def test_a_reallocation_that_does_not_net_zero_is_refused(self):
		budget, boq = self._approved_budget()
		rev = self._bev(budget, "Reallocation")
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 100
		with self.assertRaises(frappe.ValidationError):
			rev.save()

	def test_a_target_cannot_go_below_what_is_committed_or_spent(self):
		budget, boq = self._approved_budget()
		line = budget.lines[0]
		spent = line.budget_amount / 2
		frappe.db.set_value("NXG Budget Line", line.name, "actual_amount", spent)
		rev = self._bev(budget)
		rev.lines[0].revised_amount = spent - 1
		with self.assertRaises(frappe.ValidationError):
			rev.save()

	def test_a_budget_that_changed_after_preparation_is_not_overwritten(self):
		budget, boq = self._approved_budget()
		rev = self._bev(budget)
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 10
		rev.save()
		self._bev_as(["Management User"])
		self._do(rev, "Send for Approval")
		frappe.db.set_value("NXG Budget Line", rev.lines[0].budget_line, "budget_amount", rev.lines[0].current_amount + 77)
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Approve")

	def test_only_management_approves_and_one_revision_is_open(self):
		budget, boq = self._approved_budget()
		rev = self._bev(budget)
		with self.assertRaises(frappe.ValidationError):
			self._bev(budget)
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 1
		rev.save()
		self._bev_as(["Accounts User"])
		self._do(rev, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Approve")

	def test_an_applied_revision_cannot_be_deleted_or_cancelled(self):
		budget, boq = self._approved_budget()
		rev = self._bev(budget)
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 5
		rev.save()
		self._bev_apply(rev)
		with self.assertRaises(frappe.ValidationError):
			rev.delete()
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Cancel")

	def test_a_budget_revision_is_proposed_from_a_boq_revision_and_not_applied(self):
		budget, boq = self._approved_budget()
		brev = self._brev(boq)
		brev.items[0].new_qty = brev.items[0].old_qty + 6
		brev.save()
		self._brev_apply(brev)
		before = frappe.db.get_value("NXG Project Budget", budget.name, "total_budget")
		from thinknxg_aluworks.api.budget_revision import create_for_boq_revision

		self._bev_as(["Management User"])
		name = create_for_boq_revision(brev.name)
		rev = frappe.get_doc("NXG Budget Revision Request", name)
		self.assertEqual((rev.status, rev.boq_revision_request, rev.reason_category), ("Draft", brev.name, "Design Change"))
		self.assertGreater(rev.net_change, 0)
		self.assertEqual(frappe.db.get_value("NXG Project Budget", budget.name, "total_budget"), before)  # nothing applied by the proposal
		self._bev_apply(rev)
		self.assertGreater(frappe.db.get_value("NXG Project Budget", budget.name, "total_budget"), before)
		self.assertEqual(frappe.db.get_value("NXG BOQ Revision Request", brev.name, "budget_revision"), rev.name)
		with self.assertRaises(frappe.ValidationError):
			create_for_boq_revision(brev.name)  # nothing is waiting any more

	def test_a_budget_head_tag_on_the_ledger_counts_towards_that_head(self):
		budget, boq = self._approved_budget()
		from thinknxg_aluworks.budget.service import ensure_head

		ensure_head("Labour", "Labour")
		rev = self._bev(budget)
		rev.append("lines", {"budget_head": "Labour", "description": "Site labour", "revised_amount": 500})
		rev.save()
		self._bev_apply(rev)
		self.assertTrue(frappe.db.has_column("GL Entry", "budget_head"))
		company = budget.company
		expense = frappe.db.get_value("Account", {"company": company, "is_group": 0, "root_type": "Expense", "account_type": ["in", ["", None, "Expense Account"]]}, "name")
		asset = frappe.db.get_value("Account", {"company": company, "is_group": 0, "root_type": "Asset", "account_type": ["in", ["", None]]}, "name")
		if not (expense and asset):
			self.skipTest("the test company has no plain expense and asset account")
		cost_center = frappe.db.get_value("Company", company, "cost_center")
		je = frappe.get_doc({"doctype": "Journal Entry", "company": company, "posting_date": frappe.utils.today(), "accounts": [
			{"account": expense, "debit_in_account_currency": 120, "project": budget.project, "budget_head": "Labour", "cost_center": cost_center},
			{"account": asset, "credit_in_account_currency": 120, "cost_center": cost_center}]})
		je.insert(ignore_permissions=True)
		je.submit()
		from thinknxg_aluworks.budget.service import refresh_budget

		refresh_budget(budget.name)
		line = frappe.get_all("NXG Budget Line", filters={"parent": budget.name, "budget_head": "Labour"}, fields=["actual_amount", "balance_amount"])[0]
		self.assertEqual((line.actual_amount, line.balance_amount), (120, 380))

	def test_the_revision_reports_run_and_reconcile(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_project_pnl import nxg_project_pnl as pnl
		from thinknxg_aluworks.aluworks_procurement.report.nxg_boq_revision_analysis import nxg_boq_revision_analysis as boqrep
		from thinknxg_aluworks.aluworks_procurement.report.nxg_budget_revision_analysis import nxg_budget_revision_analysis as budrep

		budget, boq = self._approved_budget()
		rev = self._bev(budget)
		rev.lines[0].revised_amount = rev.lines[0].current_amount + 250
		rev.save()
		self._bev_apply(rev)
		columns, rows, message, chart, summary = budrep.execute({"budget": budget.name})
		line = next(r for r in rows if r.get("budget") == budget.name and r["budget_head"] == rev.lines[0].budget_head)
		self.assertAlmostEqual(line["revision_change"] if "revision_change" in line else line["revision_variance"], 250, places=2)
		self.assertAlmostEqual(line["revised"] - line["original"], 250, places=2)
		self.assertAlmostEqual(line["available"], line["revised"] - line["committed"] - line["actual"], places=2)
		self.assertEqual(rows[-1]["budget_head"], "Total")
		columns, rows, *_rest = boqrep.execute({"project": budget.project})
		self.assertIsInstance(rows, list)
		for group in ("Project", "Project Revision", "Budget Head", "Cost Center", "Account"):
			columns, rows, *_rest = pnl.execute({"company": budget.company, "group_by": group})
			self.assertEqual(rows[-1]["group"], "Total")
			self.assertAlmostEqual(sum(r["profit"] for r in rows[:-1]), rows[-1]["profit"], places=2)

	def test_lifecycle_from_approved_boq_through_revisions_to_project_pnl(self):
		# Enquiry, Estimate and Quotation up to the approved BOQ are covered by the earlier lifecycle tests.
		from thinknxg_aluworks.aluworks_procurement.report.nxg_project_pnl import nxg_project_pnl as pnl
		from thinknxg_aluworks.api.budget_revision import create_for_boq_revision
		from thinknxg_aluworks.budget.service import ensure_head, refresh_budget

		budget, boq = self._approved_budget()
		ensure_head("Labour", "Labour")
		scope = frappe.get_doc({"doctype": "NXG Project Revision", "project": boq.project, "reason": "Extra panels", "revision_type": "Client Variation"}).insert(ignore_permissions=True)
		frappe.db.set_value("NXG Project Revision", scope.name, "status", "Approved")
		first_requested = frappe.get_all("Material Request Item", filters={"nxg_boq_item": ["in", [r.name for r in boq.items]]}, pluck="qty")
		boq.reload()
		first_mr = boq.create_material_request()
		brev = self._brev(boq)
		brev.project_revision = scope.name
		brev.items[0].new_qty = brev.items[0].old_qty + 4
		brev.save()
		self._brev_apply(brev)
		boq.reload()
		self.assertEqual(boq.items[0].project_revision, scope.name)
		extra_mr = boq.create_material_request()
		self.assertTrue(extra_mr and extra_mr != first_mr)
		qty = sum(frappe.get_all("Material Request Item", filters={"parent": extra_mr}, pluck="qty"))
		self.assertAlmostEqual(qty, 4, places=2)  # only the added quantity is requested again
		self._bev_as(["Management User"])
		name = create_for_boq_revision(brev.name)
		bev = frappe.get_doc("NXG Budget Revision Request", name)
		bev.project_revision = scope.name
		bev.append("lines", {"budget_head": "Labour", "description": "Extra site labour", "revised_amount": 800})
		bev.save()
		self._bev_apply(bev)
		refresh_budget(budget.name)
		company = budget.company
		income = frappe.db.get_value("Account", {"company": company, "is_group": 0, "root_type": "Income"}, "name")
		expense = frappe.db.get_value("Account", {"company": company, "is_group": 0, "root_type": "Expense", "account_type": ["in", ["", None, "Expense Account"]]}, "name")
		asset = frappe.db.get_value("Account", {"company": company, "is_group": 0, "root_type": "Asset", "account_type": ["in", ["", None]]}, "name")
		if not (income and expense and asset):
			self.skipTest("the test company lacks plain income, expense and asset accounts")
		cc = frappe.db.get_value("Company", company, "cost_center")
		je = frappe.get_doc({"doctype": "Journal Entry", "company": company, "posting_date": frappe.utils.today(), "accounts": [
			{"account": asset, "debit_in_account_currency": 1500, "project": budget.project, "cost_center": cc},
			{"account": income, "credit_in_account_currency": 1500, "project": budget.project, "cost_center": cc},
			{"account": expense, "debit_in_account_currency": 300, "project": budget.project, "budget_head": "Labour", "cost_center": cc},
			{"account": asset, "credit_in_account_currency": 300, "cost_center": cc}]})
		je.project_revision = scope.name
		je.insert(ignore_permissions=True)
		je.submit()
		rows = pnl.execute({"company": company, "project": budget.project, "group_by": "Project Revision"})[1]
		mine = next(r for r in rows if r["group"] == scope.name)
		self.assertEqual((mine["income"], mine["expense"], mine["profit"]), (1500.0, 300.0, 1200.0))
		by_head = pnl.execute({"company": company, "project": budget.project, "group_by": "Budget Head"})[1]
		self.assertEqual(next(r for r in by_head if r["group"] == "Labour")["expense"], 300.0)
		labour = frappe.get_all("NXG Budget Line", filters={"parent": budget.name, "budget_head": "Labour"}, fields=["actual_amount", "budget_amount"])[0]
		self.assertEqual((labour.actual_amount, labour.budget_amount), (300, 800))
		self.assertGreater(frappe.db.get_value("NXG Project Revision", scope.name, "material_impact"), 0)
