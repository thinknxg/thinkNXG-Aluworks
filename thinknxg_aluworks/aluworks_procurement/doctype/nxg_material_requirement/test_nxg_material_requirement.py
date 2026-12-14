# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGMaterialRequirement(IntegrationTestCase):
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

	def test_requirement_is_built_per_opening_from_the_estimate(self):
		doc = self._requirement(False)
		self.assertEqual(doc.status, "Draft")
		self.assertTrue(doc.lines)
		self.assertEqual({l.opening_ref for l in doc.lines}, {"W1"})
		self.assertEqual({l.project_opening for l in doc.lines}, {self.estimate.items[0].project_opening})
		self.assertTrue(doc.items)
		self.assertEqual(sum(1 for l in doc.lines if l.status == "Stock"), len(doc.lines) - sum(1 for l in doc.lines if l.status != "Stock"))
		self.assertTrue(any(l.material_kind == "Profile" and l.uom == "Nos" and 0 < l.quantity for l in doc.lines))

	def test_one_open_requirement_per_sales_order(self):
		from thinknxg_aluworks.api.procurement import create_requirement

		doc = self._requirement(False)
		self.assertEqual(create_requirement(doc.sales_order), doc.name)
		twin = frappe.new_doc("NXG Material Requirement")
		twin.update({"sales_order": doc.sales_order, "nxg_quotation": doc.nxg_quotation})
		self.assertRaises(frappe.ValidationError, twin.insert)

	def test_a_changed_estimate_stops_the_requirement(self):
		from thinknxg_aluworks.api.procurement import create_requirement

		order = self._order()
		frappe.db.sql("update `tabNXG Estimate Material` set quantity = quantity + 5 where parent = %s and material_kind = 'Profile'", self.estimate.name)
		self.assertRaises(frappe.ValidationError, create_requirement, order)

	def test_planning_needs_a_submitted_sales_order(self):
		doc = self._requirement(False)
		self.assertRaises(frappe.ValidationError, doc.plan_materials)

	def test_planning_reserves_only_what_is_in_stock(self):
		doc = self._requirement()
		profile = next(l for l in doc.lines if l.material_kind == "Profile" and l.status == "Stock")
		self._set_stock(profile.item, 0.5)
		doc.plan_materials()
		self.assertEqual(doc.status, "Planned")
		row = next(r for r in doc.items if r.item == profile.item)
		self.assertAlmostEqual(row.reserved_qty, 0.5, places=3)
		self.assertGreater(row.shortage_qty, 0)
		self.assertGreater(doc.short_items, 0)
		held = frappe.get_all("NXG Stock Reservation", filters={"requirement": doc.name, "item": profile.item, "status": "Active"}, pluck="quantity")
		self.assertAlmostEqual(sum(held), 0.5, places=3)

	def test_planning_twice_does_not_reserve_twice(self):
		doc = self._requirement()
		profile = next(l for l in doc.lines if l.material_kind == "Profile" and l.status == "Stock")
		self._set_stock(profile.item, 100)
		doc.plan_materials()
		doc.reload().plan_materials()
		held = frappe.get_all("NXG Stock Reservation", filters={"requirement": doc.name, "item": profile.item, "status": "Active"}, pluck="quantity")
		self.assertAlmostEqual(sum(held), sum(l.quantity for l in doc.lines if l.item == profile.item), places=3)

	def test_the_shortage_is_requested_once_as_a_draft_material_request(self):
		doc = self._requirement()
		doc.plan_materials()
		name = doc.request_materials()
		self.assertTrue(name)
		mr = frappe.get_doc("Material Request", name)
		self.assertEqual((mr.docstatus, mr.material_request_type, mr.nxg_requirement), (0, "Purchase", doc.name))
		self.assertEqual({d.sales_order for d in mr.items}, {doc.sales_order})
		self.assertIsNone(doc.reload().request_materials())
		self.assertEqual(frappe.db.count("Material Request", {"nxg_requirement": doc.name}), 1)

	def test_stock_that_arrives_is_reserved_on_refresh(self):
		from thinknxg_aluworks.procurement.service import refresh_planned

		doc = self._requirement()
		profile = next(l for l in doc.lines if l.material_kind == "Profile" and l.status == "Stock")
		doc.plan_materials()
		before = next(r for r in doc.items if r.item == profile.item).shortage_qty
		self._set_stock(profile.item, 1000000)
		self.assertGreaterEqual(refresh_planned(), 1)
		doc.reload()
		self.assertEqual(next(r for r in doc.items if r.item == profile.item).shortage_qty, 0)
		self.assertGreater(before, 0)

	def test_closing_releases_the_reservations(self):
		doc = self._requirement()
		profile = next(l for l in doc.lines if l.material_kind == "Profile" and l.status == "Stock")
		self._set_stock(profile.item, 100)
		doc.plan_materials()
		doc.close_requirement()
		self.assertEqual(doc.status, "Closed")
		self.assertFalse(frappe.db.count("NXG Stock Reservation", {"requirement": doc.name, "status": "Active"}))

	def test_cancelling_the_sales_order_frees_the_stock(self):
		from thinknxg_aluworks.procurement.service import sales_order_cancelled

		doc = self._requirement()
		profile = next(l for l in doc.lines if l.material_kind == "Profile" and l.status == "Stock")
		self._set_stock(profile.item, 100)
		doc.plan_materials()
		sales_order_cancelled(frappe.get_doc("Sales Order", doc.sales_order))
		self.assertEqual(frappe.db.get_value("NXG Material Requirement", doc.name, "status"), "Cancelled")
		self.assertFalse(frappe.db.count("NXG Stock Reservation", {"requirement": doc.name, "status": "Active"}))

	def test_shortage_report_lists_open_requirements(self):
		from thinknxg_aluworks.aluworks_procurement.report.nxg_material_shortage.nxg_material_shortage import execute

		doc = self._requirement()
		doc.plan_materials()
		rows = execute({"requirement": doc.name, "only_short": 1})[1]
		self.assertTrue(rows)
		self.assertTrue(all(r["requirement"] == doc.name for r in rows))
