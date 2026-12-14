# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProductionOrder(IntegrationTestCase):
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

	def _production(self, submit=True):
		from thinknxg_aluworks.api.production import create_production_order

		order = self._order()
		if submit:
			frappe.db.set_value("Sales Order", order, "docstatus", 1)  # a test shortcut: submitting needs a full accounting setup
		return frappe.get_doc("NXG Production Order", create_production_order(order))

	def _released(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		service.plan_cutting(doc)
		service.release_to_workshop(doc)
		doc.reload()
		return doc

	def _threshold(self, mm):
		settings = frappe.get_doc("NXG Aluworks Settings")
		settings.reusable_offcut_min_mm = mm
		settings.save()

	def test_order_takes_its_openings_from_the_quotation(self):
		doc = self._production()
		self.assertEqual(doc.status, "Draft")
		self.assertEqual(len(doc.openings), 1)
		row = doc.openings[0]
		self.assertEqual((row.opening_ref, row.quantity, row.stage), ("W1", 2, "Pending"))
		self.assertTrue(row.configuration)
		self.assertEqual(doc.company, self.company)
		self.assertEqual(doc.progress_percent, 0)

	def test_one_open_production_order_per_sales_order(self):
		from thinknxg_aluworks.api.production import create_production_order

		doc = self._production()
		self.assertEqual(create_production_order(doc.sales_order), doc.name)
		twin = frappe.new_doc("NXG Production Order")
		twin.sales_order = doc.sales_order
		self.assertRaises(frappe.ValidationError, twin.insert)

	def test_a_sales_order_not_made_from_an_aluworks_quotation_is_refused(self):
		order = self._order()
		frappe.db.set_value("Sales Order", order, "nxg_quotation", None)
		doc = frappe.new_doc("NXG Production Order")
		doc.sales_order = order
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_cutting_plan_cuts_every_profile_piece_and_pane(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		plan = service.plan_cutting(doc)
		doc.reload()
		self.assertEqual((doc.status, doc.cutting_plan, plan.status), ("Planned", plan.name, "Draft"))
		comps = frappe.get_all(
			"NXG Configuration Component", filters={"parent": doc.openings[0].configuration, "parenttype": "NXG Product Configuration"},
			fields=["component_kind", "profile", "qty", "length_mm", "width_mm", "height_mm"],
		)
		profile = sum(int(round(c.qty)) * 2 for c in comps if c.component_kind == "Profile" and c.profile and c.length_mm > 0)
		panes = sum(int(round(c.qty)) * 2 for c in comps if c.component_kind == "Glass" and c.width_mm > 0 and c.height_mm > 0)
		self.assertGreater(profile, 0)
		self.assertEqual(len(plan.pieces), profile)
		self.assertEqual(len(plan.glass_pieces), panes)
		self.assertEqual(plan.unplaced_count, 0)
		self.assertGreater(plan.new_bars, 0)
		for bar in plan.bars:
			mine = [p for p in plan.pieces if p.bar_no == bar.bar_no]
			self.assertEqual(len(mine), bar.piece_count)
			self.assertAlmostEqual(sum(p.length_mm for p in mine), bar.used_mm, places=2)
			self.assertAlmostEqual(bar.stock_length_mm, bar.used_mm + bar.loss_mm + bar.remainder_mm, places=2)
		if panes:
			self.assertGreater(plan.glass_sheets_count, 0)
			self.assertIn("<svg", plan.glass_layout_html)

	def test_planning_again_keeps_a_single_plan(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		first = service.plan_cutting(doc)
		second = service.plan_cutting(doc)
		self.assertEqual(first.name, second.name)
		self.assertEqual(frappe.db.count("NXG Cutting Plan", {"production_order": doc.name}), 1)

	def test_release_needs_a_submitted_sales_order(self):
		from thinknxg_aluworks.production import service

		doc = self._production(submit=False)
		service.plan_cutting(doc)
		self.assertRaises(frappe.ValidationError, service.release_to_workshop, doc)

	def test_release_needs_a_plan(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		self.assertRaises(frappe.ValidationError, service.release_to_workshop, doc)

	def test_pieces_that_cannot_be_cut_block_the_release(self):
		from thinknxg_aluworks.production import service

		settings = frappe.get_doc("NXG Aluworks Settings")
		settings.glass_sheet_width_mm, settings.glass_sheet_height_mm = 300, 300
		settings.save()
		doc = self._production()
		plan = service.plan_cutting(doc)
		if not plan.glass_pieces and not plan.unplaced_count:
			self.skipTest("The sample configuration has no glass")
		self.assertGreater(plan.unplaced_count, 0)
		self.assertTrue(plan.warnings)
		self.assertRaises(frappe.ValidationError, service.release_to_workshop, doc)

	def test_release_registers_reusable_offcuts_and_reopening_cancels_them(self):
		from thinknxg_aluworks.production import service

		self._threshold(1)
		doc = self._production()
		plan = service.plan_cutting(doc)
		service.release_to_workshop(doc)
		doc.reload()
		self.assertEqual(doc.status, "Released")
		self.assertEqual(frappe.db.get_value("NXG Cutting Plan", plan.name, "status"), "Released")
		made = frappe.get_all("NXG Offcut", filters={"source_plan": plan.name}, fields=["name", "status", "length_mm"])
		self.assertTrue(made)
		self.assertEqual({m.status for m in made}, {"Available"})
		self.assertEqual(len(made), frappe.db.get_value("NXG Cutting Plan", plan.name, "offcuts_created"))
		self.assertRaises(frappe.ValidationError, service.plan_cutting, doc)
		service.reopen_cutting(doc)
		doc.reload()
		self.assertEqual(doc.status, "Planned")
		self.assertEqual(frappe.db.get_value("NXG Cutting Plan", plan.name, "status"), "Draft")
		self.assertEqual({m.status for m in frappe.get_all("NXG Offcut", filters={"source_plan": plan.name}, fields=["status"])}, {"Cancelled"})

	def test_a_registered_offcut_is_used_before_a_new_bar_and_returned_on_reopen(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		first = service.plan_cutting(doc)
		bar = first.bars[0]
		offcut = frappe.get_doc({
			"doctype": "NXG Offcut", "profile": bar.profile, "colour_finish": bar.colour_finish, "length_mm": 5000, "company": self.company,
		}).insert()
		second = service.plan_cutting(doc)
		self.assertIn(offcut.name, [b.offcut for b in second.bars])
		self.assertTrue(any(b.source == "Offcut" for b in second.bars))
		service.release_to_workshop(doc)
		offcut.reload()
		self.assertEqual((offcut.status, offcut.used_in_plan), ("Used", second.name))
		self.assertRaises(frappe.ValidationError, offcut.delete)
		service.reopen_cutting(doc)
		offcut.reload()
		self.assertEqual((offcut.status, offcut.used_in_plan), ("Available", None))

	def test_an_offcut_taken_by_someone_else_stops_the_release(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		first = service.plan_cutting(doc)
		bar = first.bars[0]
		offcut = frappe.get_doc({
			"doctype": "NXG Offcut", "profile": bar.profile, "colour_finish": bar.colour_finish, "length_mm": 5000, "company": self.company,
		}).insert()
		service.plan_cutting(doc)
		frappe.db.set_value("NXG Offcut", offcut.name, "status", "Scrapped")
		self.assertRaises(frappe.ValidationError, service.release_to_workshop, doc)

	def test_offcut_needs_a_length(self):
		bar = frappe.db.get_value("NXG Profile Master", {}, "name")
		doc = frappe.get_doc({"doctype": "NXG Offcut", "profile": bar, "length_mm": 0})
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_openings_move_through_the_stages(self):
		from thinknxg_aluworks.production import service

		settings = frappe.get_doc("NXG Aluworks Settings")
		settings.require_fabrication_qc = 0  # the QC gate has its own tests in Phase 8
		settings.save()
		doc = self._released()
		service.set_stage(doc, "W1", "Cutting", False)
		doc.reload()
		self.assertEqual((doc.status, doc.progress_percent), ("In Progress", 25))
		self.assertEqual(doc.openings[0].stage_by, frappe.session.user)
		self.assertRaises(frappe.ValidationError, service.set_stage, doc, "W1", "Glazing", False)
		service.set_stage(doc, "W1", "Glazing", True)
		doc.reload()
		self.assertEqual(doc.progress_percent, 75)
		service.set_stage(doc, "W1", "Ready", False)
		doc.reload()
		self.assertEqual((doc.status, doc.progress_percent), ("Completed", 100))

	def test_stages_need_a_released_order(self):
		from thinknxg_aluworks.production import service

		doc = self._production()
		self.assertRaises(frappe.ValidationError, service.set_stage, doc, "W1", "Cutting", True)

	def test_unknown_opening_is_refused(self):
		from thinknxg_aluworks.production import service

		doc = self._released()
		self.assertRaises(frappe.ValidationError, service.set_stage, doc, "W99", "Cutting", True)

	def test_cancel_returns_the_offcuts_and_the_plan(self):
		from thinknxg_aluworks.production import service

		doc = self._released()
		plan = doc.cutting_plan
		service.cancel_order(doc)
		doc.reload()
		self.assertEqual(doc.status, "Cancelled")
		self.assertEqual(frappe.db.get_value("NXG Cutting Plan", plan, "status"), "Cancelled")
		self.assertFalse(frappe.db.exists("NXG Offcut", {"source_plan": plan, "status": "Available"}))

	def test_started_work_cannot_be_cancelled(self):
		from thinknxg_aluworks.production import service

		doc = self._released()
		service.set_stage(doc, "W1", "Cutting", True)
		self.assertRaises(frappe.ValidationError, service.cancel_order, doc)

	def test_a_new_order_can_follow_a_cancelled_one(self):
		from thinknxg_aluworks.api.production import create_production_order
		from thinknxg_aluworks.production import service

		doc = self._production()
		service.cancel_order(doc)
		self.assertNotEqual(create_production_order(doc.sales_order), doc.name)

	def test_cancelling_the_sales_order_cancels_an_unstarted_order_but_not_a_started_one(self):
		from thinknxg_aluworks.production import service

		doc = self._released()
		service.set_stage(doc, "W1", "Cutting", True)
		self.assertRaises(frappe.ValidationError, service.sales_order_cancelled, frappe._dict(name=doc.sales_order))
		service.set_stage(doc, "W1", "Pending", True)
		service.sales_order_cancelled(frappe._dict(name=doc.sales_order))
		doc.reload()
		self.assertEqual(doc.status, "Cancelled")

	def test_issuing_stock_needs_a_requirement_and_a_warehouse(self):
		from thinknxg_aluworks.production import service

		doc = self._released()
		self.assertRaises(frappe.ValidationError, service.issue_materials, doc)
		doc.requirement = None
		self.assertRaises(frappe.ValidationError, service.issue_materials, doc)

	def test_issued_stock_consumes_the_reservation_and_cancelling_the_issue_restores_it(self):
		from thinknxg_aluworks.api.procurement import create_requirement
		from thinknxg_aluworks.production import service

		order = self._order()
		frappe.db.set_value("Sales Order", order, "docstatus", 1)
		requirement = create_requirement(order)
		doc = self._production_for(order)
		self.assertEqual(doc.requirement, requirement)
		item = frappe.db.get_value("NXG Requirement Item", {"parent": requirement}, "item")
		reservation = frappe.get_doc({
			"doctype": "NXG Stock Reservation", "title": "t", "requirement": requirement, "requirement_line": "x", "sales_order": order, "item": item,
			"uom": "Nos", "quantity": 1, "status": "Active",
		}).insert()
		entry = frappe._dict(nxg_production_order=doc.name, items=[frappe._dict(item_code=item)])
		service.stock_entry_submitted(entry)
		reservation.reload()
		self.assertEqual(reservation.status, "Consumed")
		service.stock_entry_cancelled(entry)
		reservation.reload()
		self.assertEqual(reservation.status, "Active")
		frappe.db.set_value("NXG Material Requirement", requirement, "status", "Closed")
		service.stock_entry_submitted(entry)
		service.stock_entry_cancelled(entry)
		reservation.reload()
		self.assertEqual(reservation.status, "Released")

	def _production_for(self, order):
		from thinknxg_aluworks.api.production import create_production_order

		return frappe.get_doc("NXG Production Order", create_production_order(order))

	def test_progress_report_lists_the_openings(self):
		from thinknxg_aluworks.aluworks_production.report.nxg_production_progress.nxg_production_progress import execute

		doc = self._production()
		columns, rows = execute({"sales_order": doc.sales_order})[:2]
		self.assertTrue(columns)
		self.assertEqual([(r.opening_ref, r.stage) for r in rows], [("W1", "Pending")])

	def test_sales_order_button_script_is_published(self):
		self.assertIn("create_production_order", open(frappe.get_app_path("thinknxg_aluworks", "public", "js", "sales_order.js")).read())

	def _stage_all_ready(self, doc):
		for row in doc.openings:
			row.stage = "Ready"
		doc.flags.ignore_permissions = True
		doc.save()
		doc.reload()
		return doc

	def _reserve(self, order, quantity=6):
		from thinknxg_aluworks.api.procurement import create_requirement

		requirement = create_requirement(order)
		item = frappe.db.get_value("NXG Requirement Item", {"parent": requirement}, "item")
		frappe.db.set_value("Item", item, "valuation_rate", 10)
		frappe.get_doc({
			"doctype": "NXG Stock Reservation", "title": "t", "requirement": requirement, "requirement_line": "x", "sales_order": order, "item": item,
			"uom": frappe.db.get_value("Item", item, "stock_uom"), "quantity": quantity, "status": "Active",
		}).insert()
		return requirement, item

	def _ready_order(self, quantity, **fields):
		order = self._order()
		frappe.db.set_value("Sales Order", order, "docstatus", 1)
		requirement, item = self._reserve(order, quantity)
		doc = self._production_for(order)
		doc.db_set("status", "Released")
		doc.reload()
		for key, value in fields.items():
			doc.set(key, value)
		doc.flags.ignore_permissions = True
		doc.save()
		return doc, requirement, item

	def test_finished_goods_make_one_manufacture_entry_per_opening(self):
		from thinknxg_aluworks.production import service

		warehouse = self._warehouse()
		doc, requirement, item = self._ready_order(6, issue_warehouse=warehouse, fg_warehouse=warehouse)
		self.assertEqual(doc.requirement, requirement)
		self.assertRaises(frappe.ValidationError, service.receive_finished_goods, doc)  # the openings are not Ready
		self._stage_all_ready(doc)
		self.assertEqual(doc.status, "Completed")
		made = service.receive_finished_goods(doc)
		self.assertEqual(len(made), len([r for r in doc.openings if r.quantity]))
		total = 0
		for name, row in zip(made, doc.openings):
			entry = frappe.get_doc("Stock Entry", name)
			self.assertEqual(entry.purpose, "Manufacture")
			finished = [i for i in entry.items if i.is_finished_item]
			self.assertEqual(len(finished), 1)
			self.assertEqual(finished[0].item_code, row.finished_item)
			self.assertEqual(finished[0].qty, row.quantity)
			self.assertEqual(finished[0].t_warehouse, warehouse)
			self.assertEqual(frappe.db.get_value("Item", row.finished_item, "is_stock_item"), 1)
			total += sum(i.qty for i in entry.items if i.item_code == item)
		self.assertAlmostEqual(total, 6, places=5)
		doc.reload()
		self.assertTrue(all(r.finished_entry for r in doc.openings))
		self.assertRaises(frappe.ValidationError, service.receive_finished_goods, doc)  # not twice

	def test_a_plain_material_issue_blocks_the_receipt(self):
		from thinknxg_aluworks.production import service

		warehouse = self._warehouse()
		doc, requirement, item = self._ready_order(3, issue_warehouse=warehouse, fg_warehouse=warehouse)
		issue = service.issue_materials(doc)
		self.assertEqual(frappe.db.get_value("Stock Entry", issue, "purpose"), "Material Issue")
		self._stage_all_ready(doc)
		self.assertRaises(frappe.ValidationError, service.receive_finished_goods, doc)

	def test_issue_goes_to_work_in_progress_when_one_is_set(self):
		from thinknxg_aluworks.production import service

		warehouse = self._warehouse()
		wip = frappe.db.get_value("Warehouse", {"company": frappe.db.get_value("Warehouse", warehouse, "company"), "is_group": 0, "name": ["!=", warehouse]})
		if not wip:
			self.skipTest("the company has only one warehouse")
		doc, requirement, item = self._ready_order(2, issue_warehouse=warehouse, wip_warehouse=wip)
		entry = frappe.get_doc("Stock Entry", service.issue_materials(doc))
		self.assertEqual(entry.purpose, "Material Transfer for Manufacture")
		self.assertTrue(all(i.s_warehouse == warehouse and i.t_warehouse == wip for i in entry.items))

	def test_manufacture_consumes_reservations_unless_the_issue_already_did(self):
		from thinknxg_aluworks.production import service

		doc, requirement, item = self._ready_order(1)
		name = frappe.db.get_value("NXG Stock Reservation", {"requirement": requirement, "item": item})
		entry = frappe._dict(nxg_production_order=doc.name, purpose="Manufacture", items=[frappe._dict(item_code=item)])
		service.stock_entry_submitted(entry)  # no issue entry on the order: the manufacture consumes the materials itself
		self.assertEqual(frappe.db.get_value("NXG Stock Reservation", name, "status"), "Consumed")
		service.stock_entry_cancelled(entry)
		self.assertEqual(frappe.db.get_value("NXG Stock Reservation", name, "status"), "Active")

	def test_delivery_switches_to_the_finished_item_once_it_is_in_stock(self):
		from thinknxg_aluworks.production import service

		warehouse = self._warehouse()
		doc, requirement, item = self._ready_order(4, issue_warehouse=warehouse, fg_warehouse=warehouse)
		self._stage_all_ready(doc)
		made = service.receive_finished_goods(doc)
		line = frappe.db.get_value("Sales Order Item", {"parent": doc.sales_order, "nxg_project_opening": doc.openings[0].project_opening}, ["name", "item_code"], as_dict=True)
		service.switch_to_finished_items(doc.sales_order)
		self.assertEqual(frappe.db.get_value("Sales Order Item", line.name, "item_code"), line.item_code)  # the entries are still drafts
		for name in made:
			frappe.db.set_value("Stock Entry", name, "docstatus", 1)  # a test shortcut: submitting needs stock and a full accounting setup
		service.switch_to_finished_items(doc.sales_order)
		self.assertEqual(frappe.db.get_value("Sales Order Item", line.name, "item_code"), doc.openings[0].finished_item)
		self.assertEqual(frappe.db.get_value("Sales Order Item", line.name, "warehouse"), warehouse)

	def test_finished_goods_report_runs(self):
		from importlib import import_module

		module = import_module("thinknxg_aluworks.aluworks_production.report.nxg_finished_goods_stock.nxg_finished_goods_stock")
		columns, rows = module.execute({})
		self.assertTrue(columns)
		self.assertIsInstance(rows, list)

	def test_fields_exist(self):
		for dt, field in (("NXG Production Order", "fg_warehouse"), ("NXG Production Order", "wip_warehouse"), ("NXG Production Opening", "finished_item"), ("NXG Production Opening", "finished_entry")):
			self.assertTrue(frappe.get_meta(dt).get_field(field), field)
