# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGEstimate(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def setUp(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		self.company = frappe.defaults.get_defaults().company
		self.sheet = frappe.db.get_value("NXG Cost Sheet", {"sheet_name": "SAMPLE Rates", "docstatus": 1})
		self.assertTrue(self.sheet, "the sample cost sheet needs a default company with a currency")
		self.enquiry = frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": self.company, "customer_name": "_Test Est", "mobile_no": "+96890000011",
				"project_name": "_Test Est Project", "project_type": "Residential", "material_type": "Aluminium",
			}
		).insert().name
		self.opening = self._opening("W1", 1800, 1200)
		self.config = self._approved(self.opening)

	def _opening(self, ref, width, height, quantity=1):
		return frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": self.enquiry, "opening_ref": ref, "floor": "1", "product_category": "Window",
			 "width_mm": width, "height_mm": height, "quantity": quantity}
		).insert().name

	def _approved(self, opening, **kw):
		from thinknxg_aluworks.workflows.service import apply as workflow

		values = {
			"doctype": "NXG Product Configuration", "project_opening": opening, "product_system": "SAMPLE Aluminium Sliding Window",
			"product_series": "SAMPLE Aluminium Sliding Window-S1", "layout_template": "2 Panel Sliding", "glass_specification": "SAMPLE 6mm Clear",
		}
		values.update(kw)
		cfg = frappe.get_doc(values).insert()
		workflow("NXG Product Configuration", cfg.name, "Approve")
		return cfg.name

	def _estimate(self, **kw):
		values = {"doctype": "NXG Estimate", "enquiry": self.enquiry, "cost_sheet": self.sheet}
		values.update(kw)
		return frappe.get_doc(values).insert()

	def _sheet(self, rates, **kw):
		values = {
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test Sheet", "company": self.company,
			"currency": frappe.get_cached_value("Company", self.company, "default_currency"), "valid_from": "2020-01-01", "rates": rates,
			"process_rates": [{"technology": "All", "fabrication_per_sqm": 1, "installation_per_sqm": 1}],
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_estimate_prices_the_openings(self):
		est = self._estimate()
		self.assertEqual(est.status, "Costed")
		self.assertEqual(est.version, 1)
		self.assertEqual(est.unpriced_count, 0)
		self.assertGreater(est.total_selling, est.total_cost)
		self.assertEqual({m.material_kind for m in est.materials}, {"Profile", "Glass", "Hardware"})
		self.assertEqual(est.items[0].configuration, self.config)
		self.assertEqual(est.conversion_rate, 1)
		self.assertEqual(est.overhead_percent, 8)
		self.assertEqual(est.margin_percent, 15)

	def test_openings_carry_the_configuration_elevation(self):
		est = self._estimate()
		est.run_method("onload")
		drawings = est.get("__onload")["elevations"]
		self.assertEqual(list(drawings), [self.config])
		self.assertIn("<svg", drawings[self.config])
		self.assertIn(">P1<", drawings[self.config])
		self.assertEqual(est.items[0].meta.get_field("elevation_diagram").fieldtype, "Data")

	def test_materials_show_the_finish_rates_of_the_components_table(self):
		finish = "SAMPLE Black RAL 9005"
		opening = self._opening("W2", 1500, 1000)
		cfg = self._approved(opening, colour_finish=finish)
		est = self._estimate()
		comps = frappe.get_doc("NXG Product Configuration", cfg).components
		coated = {c.profile: c for c in comps if c.component_kind == "Profile" and c.finish_rate}
		self.assertTrue(coated)
		rows = {m.profile: m for m in est.materials if m.material_kind == "Profile" and m.colour_finish == finish}
		for profile, comp in coated.items():
			self.assertEqual(rows[profile].colour_finish, finish)
			self.assertAlmostEqual(rows[profile].finish_rate, comp.finish_rate, places=4)
			self.assertEqual(rows[profile].finish_basis, comp.finish_basis)
		finish_rows = [m for m in est.materials if m.material_kind == "Finish"]
		self.assertTrue(finish_rows)
		self.assertTrue(all(m.colour_finish == finish and m.finish_rate == m.rate for m in finish_rows))
		for m in est.materials:
			if m.material_kind in ("Glass", "Hardware"):
				self.assertFalse(m.colour_finish or m.finish_rate, m.description)
		# the first opening has no finish: its profile rows carry none
		self.assertTrue([m for m in est.materials if m.material_kind == "Profile" and not m.colour_finish])

	def test_materials_name_their_opening_and_configuration_and_stay_grouped(self):
		opening = self._opening("W2", 1500, 1000)
		cfg = self._approved(opening)
		est = self._estimate()
		title = frappe.db.get_value("NXG Product Configuration", cfg, "title")
		rows = [m for m in est.materials if m.configuration_title == title]
		self.assertTrue(rows)
		self.assertTrue(all(m.opening_ref == "W2" for m in rows))
		owners = [m.opening_ref for m in est.materials]
		collapsed = [o for i, o in enumerate(owners) if i == 0 or o != owners[i - 1]]
		self.assertEqual(len(collapsed), len(set(owners)), "rows of one opening must be contiguous")
		# the order inside a configuration is the order of its Components table
		order = []
		for c in frappe.get_doc("NXG Product Configuration", cfg).components:
			ref = c.profile or c.hardware or c.item or ("glass" if c.component_kind == "Glass" else None)
			if ref and ref not in order:
				order.append(ref)
		shown = [m.profile or m.hardware or m.item or ("glass" if m.material_kind == "Glass" else None) for m in rows if m.material_kind != "Finish"]
		self.assertEqual([x for x in order if x in shown], [x for x in shown if x in order])

	def test_opening_quantity_multiplies_totals(self):
		one = self._estimate()
		frappe.db.set_value("NXG Project Opening", self.opening, "quantity", 3)
		three = self._estimate()
		self.assertAlmostEqual(three.total_cost, one.total_cost * 3, delta=0.01)
		self.assertEqual(three.total_units, 3)
		self.assertEqual(three.version, 2)

	def test_missing_rates_keep_the_estimate_in_draft(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		sheet = self._sheet([]).insert()
		sheet.rates = []
		profile = frappe.db.get_value("NXG Profile Master", {"profile_code": "SAMPLE-AF-100"})
		sheet.append("rates", {"rate_for": "Profile", "profile": profile, "rate_basis": "Per Kg", "rate": 1})
		sheet.save()
		sheet.submit()
		est = self._estimate(cost_sheet=sheet.name)
		self.assertEqual(est.status, "Draft")
		self.assertGreater(est.unpriced_count, 0)
		self.assertTrue(est.warnings)
		self.assertRaises(frappe.ValidationError, workflow, "NXG Estimate", est.name, "Approve")

	def test_opening_without_approved_configuration_is_unpriced(self):
		self._opening("W2", 1000, 1000)
		est = self._estimate()
		self.assertEqual(est.status, "Draft")
		self.assertTrue(any(i.remarks == "No approved configuration" for i in est.items))

	def test_approve_locks_supersedes_and_links_enquiry(self):
		from thinknxg_aluworks.api.estimation import new_version
		from thinknxg_aluworks.workflows.service import apply as workflow

		first = self._estimate()
		workflow("NXG Estimate", first.name, "Approve")
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "active_estimate"), first.name)
		locked = frappe.get_doc("NXG Estimate", first.name)
		locked.notes = "change"
		self.assertRaises(frappe.ValidationError, locked.save)
		second = new_version(first.name)
		second.insert()
		self.assertEqual(second.version, 2)
		workflow("NXG Estimate", second.name, "Approve")
		self.assertEqual(frappe.db.get_value("NXG Estimate", first.name, "status"), "Superseded")
		self.assertEqual(frappe.db.get_value("NXG Enquiry", self.enquiry, "active_estimate"), second.name)

	def test_approval_refused_when_configuration_changed(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		est = self._estimate()
		self._approved(self.opening)
		self.assertRaises(frappe.ValidationError, workflow, "NXG Estimate", est.name, "Approve")
		est.reload()
		est.save()
		self.assertNotEqual(est.items[0].configuration, self.config)
		workflow("NXG Estimate", est.name, "Approve")

	def test_overhead_and_margin_can_be_overridden(self):
		base = self._estimate()
		est = self._estimate(overhead_percent=0, margin_percent=0)
		self.assertEqual(est.total_selling, est.total_cost)
		self.assertLess(est.total_cost, base.total_cost)

	def test_cost_sheet_must_be_submitted_and_same_company(self):
		draft = self._sheet([]).insert()
		self.assertRaises(frappe.ValidationError, self._estimate, cost_sheet=draft.name)

	def test_foreign_currency_sheet_uses_conversion_rate(self):
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if company_currency == "USD":
			self.skipTest("company currency is USD; no foreign currency to test with")
		frappe.db.set_value("Currency", "USD", "enabled", 1)
		base = frappe.get_doc("NXG Cost Sheet", self.sheet)
		copy = frappe.copy_doc(base)
		copy.sheet_name = "_Test USD"
		copy.currency = "USD"
		copy.valid_from = "2020-01-01"
		copy.insert()
		copy.submit()
		est = self._estimate(cost_sheet=copy.name, conversion_rate=0.5)
		ref = self._estimate()
		self.assertEqual(est.conversion_rate, 0.5)
		self.assertAlmostEqual(est.total_cost, ref.total_cost * 0.5, delta=ref.total_cost * 0.01)

	def test_foreign_currency_without_rate_is_an_error(self):
		company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
		if company_currency == "USD":
			self.skipTest("company currency is USD")
		frappe.db.set_value("Currency", "USD", "enabled", 1)
		frappe.db.delete("Currency Exchange", {"from_currency": "USD", "to_currency": company_currency})
		copy = frappe.copy_doc(frappe.get_doc("NXG Cost Sheet", self.sheet))
		copy.sheet_name = "_Test USD"
		copy.currency = "USD"
		copy.valid_from = "2020-01-01"
		copy.insert()
		copy.submit()
		self.assertRaises(frappe.ValidationError, self._estimate, cost_sheet=copy.name)

	def test_estimate_sheet_print_shows_the_finish_columns(self):
		frappe_html = frappe.db.get_value("Print Format", "NXG Estimate Sheet", "html")
		est = self._estimate()
		html = frappe.render_template(frappe_html, {"doc": est})
		for label in ("Finish Type", "Finish Rate"):
			self.assertIn(label, html)
		for label in ("NXG Colour Finish", "Finish Rate Basis", "Finish Rate Source"):
			self.assertNotIn(label, html)

	def test_reports_run(self):
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_bill_of_materials.nxg_estimate_bill_of_materials import execute as bom
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_versions.nxg_estimate_versions import execute as versions

		est = self._estimate()
		columns, data = versions({"enquiry": self.enquiry})[:2]
		self.assertEqual([r["name"] for r in data], [est.name])
		columns, data = bom({"estimate": est.name})[:2]
		self.assertEqual(data[-1]["material_kind"], "Total")
		self.assertEqual(bom({})[1], [])
		fields = [c["fieldname"] for c in columns]
		for key in ("colour_finish", "finish_type", "finish_rate", "finish_basis", "finish_rate_source"):
			self.assertIn(key, fields)

	def test_default_cost_sheet_and_exchange_helpers(self):
		from thinknxg_aluworks.api.estimation import default_cost_sheet, fetch_conversion_rate

		found = default_cost_sheet(self.company)
		self.assertTrue(found and found["name"])
		self.assertEqual(fetch_conversion_rate(self.sheet)["rate"], 1)

	def test_default_finish_rates_and_bulk_change_api(self):
		from thinknxg_aluworks.api import estimation as api

		for name, rate in (("_Test Finish", 3.0),):
			if not frappe.db.exists("NXG Colour Finish", name):
				frappe.get_doc({"doctype": "NXG Colour Finish", "finish_name": name, "finish_type": "Powder Coating"}).insert()
			frappe.db.set_value("NXG Colour Finish", name, {"default_rate": rate, "default_rate_basis": "Per Kg", "disabled": 0})
		defaults = {r["colour_finish"]: r for r in api.default_finish_rates()}
		self.assertEqual(defaults["_Test Finish"]["rate"], 3.0)
		self.assertEqual(defaults["_Test Finish"]["profile_role"], "")
		out = api.bulk_change_finish_rates("[]", "Add Missing")
		self.assertIn("_Test Finish", [r["colour_finish"] for r in out["rows"]])
		out = api.bulk_change_finish_rates(frappe.as_json(out["rows"]), "Increase by %", 10, "Powder Coating", "Frame", None, 1)
		frame = [r for r in out["rows"] if r["profile_role"] == "Frame" and r["colour_finish"] == "_Test Finish"][0]
		self.assertAlmostEqual(frame["rate"], 3.3)
		self.assertRaises(frappe.ValidationError, api.bulk_change_finish_rates, "[]", "Set Rate", 0)

	def test_a_sheet_with_a_profile_type_row_saves_and_costs(self):
		base = frappe.get_doc("NXG Cost Sheet", self.sheet)
		finish = base.finish_rates[0].colour_finish
		doc = frappe.get_doc({
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test Role Sheet", "company": base.company, "currency": base.currency, "valid_from": "2020-01-03",
			"rates": [{k: r.get(k) for k in ("rate_for", "profile", "hardware", "glass_specification", "item", "rate_basis", "rate")} for r in base.rates],
			"finish_rates": [{"colour_finish": finish, "rate_basis": "Per Kg", "rate": 1}, {"colour_finish": finish, "profile_role": "Frame", "rate_basis": "Per Kg", "rate": 2}],
		})
		doc.insert()
		self.assertEqual(doc.finish_rates[1].profile_role, "Frame")
		self.assertTrue(doc.finish_rates[0].finish_type)
		doc.append("finish_rates", {"colour_finish": finish, "profile_role": "Frame", "rate_basis": "Per Kg", "rate": 3})
		self.assertRaises(frappe.ValidationError, doc.save)

	def _full_sheet(self, **kw):
		"""A submitted copy of the sample sheet with labour, transport and contingency, to exercise every cost component."""
		base = frappe.get_doc("NXG Cost Sheet", self.sheet)
		doc = frappe.get_doc({
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test Full Sheet", "company": base.company, "currency": base.currency, "valid_from": "2020-01-02",
			"overhead_percent": 10, "margin_percent": 20, "glass_wastage_percent": 5, "contingency_percent": kw.get("contingency", 4),
			"rates": [{k: r.get(k) for k in ("rate_for", "profile", "hardware", "glass_specification", "item", "rate_basis", "rate")} for r in base.rates],
			"finish_rates": [{k: r.get(k) for k in ("colour_finish", "rate_basis", "rate")} for r in base.finish_rates],
			"process_rates": [{"technology": "All", "fabrication_per_sqm": 5, "fabrication_per_opening": 3, "installation_per_sqm": 2, "installation_per_opening": 1,
							   "labour_per_sqm": 4, "labour_per_opening": 2, "transport_per_sqm": 1, "transport_per_opening": 5}],
		})
		doc.insert()
		doc.submit()
		return doc

	def test_cost_sheet_lines_sections_and_totals_agree(self):
		import json

		est = self._estimate()
		self.assertTrue(est.item_costs and est.sections)
		for item in est.items:
			lines = [c.unit_amount for c in est.item_costs if c.project_opening == item.project_opening]
			direct = item.unit_material + item.unit_fabrication + item.unit_labour + item.unit_installation + item.unit_transport
			self.assertAlmostEqual(sum(lines), direct, delta=0.01)
		for key in ("total_cost", "total_selling", "total_material"):
			self.assertAlmostEqual(sum(s.get(key) for s in est.sections), est.get(key), delta=0.01)
		self.assertAlmostEqual(est.grand_total, est.total_selling + est.total_tax, delta=0.01)
		snap = json.loads(est.inputs_snapshot)
		self.assertEqual(snap["cost_sheet"], self.sheet)
		self.assertEqual(snap["configurations"][self.opening], self.config)

	def test_labour_transport_and_contingency_flow_from_the_cost_sheet(self):
		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		self.assertEqual(est.contingency_percent, 4)
		self.assertGreater(est.total_labour, 0)
		self.assertGreater(est.total_transport, 0)
		self.assertGreater(est.total_contingency, 0)
		kinds = {c.line_kind for c in est.item_costs}
		self.assertTrue({"Labour", "Transport", "Fabrication", "Installation"} <= kinds)
		direct = est.total_material + est.total_fabrication + est.total_labour + est.total_installation + est.total_transport
		self.assertAlmostEqual(est.total_contingency, direct * 0.04, delta=0.05)
		self.assertAlmostEqual(est.total_cost, direct + est.total_contingency + est.total_overhead, delta=0.05)

	def test_a_contingency_amount_is_kept_on_the_estimate(self):
		sheet = self._full_sheet()
		est = frappe.get_doc({"doctype": "NXG Estimate", "enquiry": self.enquiry, "cost_sheet": sheet.name, "contingency_amount": 75}).insert()
		self.assertAlmostEqual(est.total_contingency, 75, delta=0.05)
		est.contingency_amount = 0
		est.save()
		self.assertAlmostEqual(est.total_contingency, (est.total_material + est.total_fabrication + est.total_labour + est.total_installation + est.total_transport) * 0.04, delta=0.05)

	def test_project_rates_start_from_the_cost_sheet_and_leave_it_unchanged(self):
		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		row = [r for r in sheet.process_rates if r.technology in ("All", "Aluminium")][0]
		self.assertEqual(frappe.utils.flt(est.opening_rates[0].labour_per_opening), frappe.utils.flt(row.labour_per_opening))
		self.assertEqual(frappe.utils.flt(est.opening_rates[0].transport_per_opening), frappe.utils.flt(row.transport_per_opening))
		est.opening_rates[0].labour_quantity, est.opening_rates[0].labour_per_opening = 4, 25
		est.opening_rates[0].transport_quantity, est.opening_rates[0].transport_per_opening = 2, 30
		est.save()
		self.assertEqual((est.labour_rate, est.transport_rate), (100, 60))
		self.assertAlmostEqual(est.total_labour, 100, delta=0.05)
		self.assertAlmostEqual(est.total_transport, 60, delta=0.05)
		self.assertEqual(frappe.db.get_value("NXG Cost Sheet Process Rate", row.name, "labour_per_opening"), 2)  # the cost sheet keeps its own rate
		other = self._estimate(cost_sheet=sheet.name)
		self.assertEqual(other.labour_rate, 0)  # another estimate of the project keeps the sheet's rates

	def test_a_material_rate_override_is_priced_in_this_estimate_only(self):
		sheet = self._full_sheet()
		plain = self._estimate(cost_sheet=sheet.name)
		glass = [r for r in sheet.rates if r.rate_for == "Glass"][0]
		est = frappe.get_doc("NXG Estimate", plain.name)
		est.append("rate_overrides", {"rate_for": "Glass", "glass_specification": glass.glass_specification, "rate": glass.rate * 3, "reason": "Supplier quote"})
		est.save()
		self.assertGreater(est.total_material, plain.total_material)
		self.assertEqual(est.rate_overrides[0].sheet_rate, glass.rate)
		self.assertEqual(frappe.db.get_value("NXG Cost Sheet Rate", glass.name, "rate"), glass.rate)
		est.rate_overrides = []
		est.save()
		self.assertAlmostEqual(est.total_material, plain.total_material, places=2)

	def test_only_a_costing_manager_changes_project_rates(self):
		from thinknxg_aluworks.tests.wf_support import act_as

		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		act_as(self, "Estimation Engineer")
		est = frappe.get_doc("NXG Estimate", est.name)
		est.opening_rates[0].labour_quantity = 3
		self.assertRaises(frappe.ValidationError, est.save)
		est.reload()
		est.contingency_amount = 10  # a contingency amount is an ordinary estimate input
		est.save()
		act_as(self, "Costing Manager")
		est = frappe.get_doc("NXG Estimate", est.name)
		est.opening_rates[0].labour_quantity = 3
		est.save()

	def test_every_opening_gets_a_rate_row_from_the_cost_sheet(self):
		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		self.assertEqual([r.project_opening for r in est.opening_rates], [self.opening])
		row, sheet_row = est.opening_rates[0], sheet.process_rates[0]
		self.assertEqual((row.labour_per_opening, row.transport_per_opening), (sheet_row.labour_per_opening, sheet_row.transport_per_opening))
		self.assertEqual((row.labour_rate, row.transport_amount, row.individual), (0, 0, 0))
		est.save()
		self.assertEqual(len(est.opening_rates), 1)  # saving again does not add rows
		self.assertEqual(frappe.db.get_value("NXG Cost Sheet Process Rate", sheet_row.name, "labour_per_opening"), sheet_row.labour_per_opening)

	def test_an_opening_rate_is_quantity_times_rate_and_the_sheet_is_left_alone(self):
		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		row = est.opening_rates[0]
		row.labour_quantity, row.labour_per_opening = 2, 50
		row.transport_quantity, row.transport_per_opening = 25, 4
		est.save()
		row = est.opening_rates[0]
		self.assertEqual((row.labour_rate, row.transport_amount, row.individual), (100, 100, 1))
		self.assertAlmostEqual(est.total_labour, 100, delta=0.05)
		self.assertAlmostEqual(est.total_transport, 100, delta=0.05)
		est = frappe.get_doc("NXG Estimate", est.name)  # reopened: what was typed is still there
		self.assertEqual((est.opening_rates[0].labour_quantity, est.opening_rates[0].labour_per_opening), (2, 50))
		self.assertEqual(frappe.db.get_value("NXG Cost Sheet Process Rate", sheet.process_rates[0].name, "labour_per_opening"), 2)
		est.save()
		self.assertEqual((est.opening_rates[0].labour_per_opening, est.opening_rates[0].individual), (50, 1))  # saving again keeps what was typed

	def test_apply_rates_sets_openings_and_respects_their_own_rates(self):
		from thinknxg_aluworks.tests.wf_support import act_as

		sheet = self._full_sheet()
		est = self._estimate(cost_sheet=sheet.name)
		done = est.apply_shared_rates("All Openings", labour_quantity=2, labour_per_opening=60)
		self.assertEqual((done["applied"], done["skipped"]), (1, 0))
		est.reload()
		self.assertEqual((est.opening_rates[0].labour_rate, est.opening_rates[0].individual), (120, 0))
		self.assertAlmostEqual(est.total_labour, 120, delta=0.05)
		est.opening_rates[0].labour_per_opening = 70
		est.save()
		done = est.apply_shared_rates("All Openings", labour_per_opening=80)
		self.assertEqual((done["applied"], done["skipped"]), (0, 1))
		done = est.apply_shared_rates("All Openings", labour_per_opening=80, overwrite=1)
		self.assertEqual((done["applied"], done["skipped"]), (1, 0))
		est.reload()
		self.assertEqual((est.opening_rates[0].labour_rate, est.opening_rates[0].individual), (160, 0))
		act_as(self, "Estimation Engineer")
		est = frappe.get_doc("NXG Estimate", est.name)
		self.assertRaises(frappe.ValidationError, est.apply_shared_rates, "All Openings", labour_per_opening=1)

	def test_changing_a_dimension_recalculates_the_estimate(self):
		sheet = self._full_sheet()
		before = self._estimate(cost_sheet=sheet.name)
		frappe.db.set_value("NXG Project Opening", self.opening, {"width_mm": 2400, "height_mm": 1500})
		cfg = frappe.get_doc("NXG Product Configuration", self.config)
		self.assertTrue(cfg.name)
		after = self._estimate(cost_sheet=sheet.name)
		self.assertEqual(after.version, before.version + 1)

	def test_estimate_workflow_submit_reject_and_revise(self):
		from thinknxg_aluworks.api.estimation import new_version
		from thinknxg_aluworks.workflows.service import apply as workflow

		est = self._estimate()
		self.assertEqual(workflow("NXG Estimate", est.name, "Submit for Approval"), "Submitted")
		locked = frappe.get_doc("NXG Estimate", est.name)
		locked.notes = "edited while waiting for approval"
		self.assertRaises(frappe.ValidationError, locked.save)
		self.assertRaises(frappe.ValidationError, workflow, "NXG Estimate", est.name, "Reject")  # a reason is needed first
		locked = frappe.get_doc("NXG Estimate", est.name)
		locked.rejection_reason = "Rates are out of date"
		locked.save()  # only the approval tracking may change on a locked estimate
		self.assertEqual(workflow("NXG Estimate", est.name, "Reject"), "Rejected")
		rejected = frappe.get_doc("NXG Estimate", est.name)
		self.assertEqual((rejected.rejected_by, rejected.rejection_reason), (frappe.session.user, "Rates are out of date"))
		draft = new_version(est.name, "Refreshed rates")
		self.assertEqual((draft.status, draft.revision_of, draft.revision_reason), ("Draft", est.name, "Refreshed rates"))
		self.assertFalse(draft.item_costs or draft.sections or draft.items)
		draft.insert()
		self.assertEqual((draft.version, draft.status), (2, "Costed"))
		self.assertEqual(frappe.db.get_value("NXG Estimate", est.name, "status"), "Rejected")

	def test_a_revision_never_changes_the_approved_estimate(self):
		from thinknxg_aluworks.api.estimation import new_version
		from thinknxg_aluworks.workflows.service import apply as workflow

		est = self._estimate()
		workflow("NXG Estimate", est.name, "Approve")
		approved_total = frappe.db.get_value("NXG Estimate", est.name, "total_selling")
		revised = new_version(est.name, "Bigger scope")
		revised.insert()
		again = frappe.get_doc("NXG Estimate", est.name)
		self.assertEqual((again.status, again.total_selling), ("Approved", approved_total))
		workflow("NXG Estimate", revised.name, "Approve")
		self.assertEqual(frappe.db.get_value("NXG Estimate", est.name, "status"), "Superseded")
		self.assertEqual(frappe.db.get_value("NXG Estimate", est.name, "total_selling"), approved_total)

	def test_approved_estimate_keeps_its_figures_when_a_newer_sheet_exists(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		est = self._estimate()
		workflow("NXG Estimate", est.name, "Approve")
		before = frappe.db.get_value("NXG Estimate", est.name, ["total_selling", "total_material", "cost_sheet"], as_dict=True)
		self._full_sheet()
		after = frappe.db.get_value("NXG Estimate", est.name, ["total_selling", "total_material", "cost_sheet"], as_dict=True)
		self.assertEqual(before, after)

	def test_compare_versions_and_summary(self):
		from thinknxg_aluworks.api.estimation import compare_versions, estimate_summary

		first = self._estimate()
		self._opening("W2", 1000, 1000, quantity=2)
		second = self._estimate()
		res = compare_versions(first.name, second.name)
		status = {r["opening_ref"]: r["status"] for r in res["rows"]}
		self.assertEqual(status["W1"], "Same")
		self.assertEqual(status["W2"], "Added")
		self.assertAlmostEqual(res["totals"]["total_selling"]["diff"], second.total_selling - first.total_selling, delta=0.01)
		summary = estimate_summary(second.name)
		self.assertAlmostEqual(sum(p["amount"] for p in summary["breakdown"]), second.total_selling, delta=0.05)
		self.assertEqual(summary["openings"], 2)

	def test_compare_refuses_versions_of_different_enquiries(self):
		from thinknxg_aluworks.api.estimation import compare_versions

		est = self._estimate()
		other = frappe.get_doc({"doctype": "NXG Enquiry", "company": self.company, "customer_name": "_Test Other", "mobile_no": "+96890000012",
								"project_name": "_Test Other", "project_type": "Residential", "material_type": "Aluminium"}).insert()
		opening = frappe.get_doc({"doctype": "NXG Project Opening", "enquiry": other.name, "opening_ref": "X1", "floor": "1", "product_category": "Window",
								  "width_mm": 1000, "height_mm": 1000, "quantity": 1}).insert().name
		self._approved(opening)
		foreign = frappe.get_doc({"doctype": "NXG Estimate", "enquiry": other.name, "cost_sheet": self.sheet}).insert()
		self.assertRaises(frappe.ValidationError, compare_versions, est.name, foreign.name)

	def test_estimate_reports_use_the_stored_figures(self):
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_cost_breakdown.nxg_estimate_cost_breakdown import execute as breakdown
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_cost_sheet_lines.nxg_estimate_cost_sheet_lines import execute as lines
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_revision_comparison.nxg_estimate_revision_comparison import execute as compare
		from thinknxg_aluworks.aluworks_estimation.report.nxg_estimate_section_summary.nxg_estimate_section_summary import execute as sections

		est = self._estimate()
		second = self._estimate()
		data = breakdown({"estimate": est.name})[1]
		self.assertAlmostEqual(data[-1]["total_selling"], est.total_selling, delta=0.01)
		self.assertAlmostEqual(sum(r["total_selling"] for r in data[:-1]), est.total_selling, delta=0.05)
		sec = sections({"estimate": est.name})[1]
		self.assertAlmostEqual(sec[-1]["total_selling"], est.total_selling, delta=0.01)
		every = lines({"estimate": est.name})[1]
		parts = lines({"estimate": est.name, "group": "Materials"})[1][-1]["total_amount"] + lines({"estimate": est.name, "group": "Labour and Conversion"})[1][-1]["total_amount"]
		self.assertAlmostEqual(every[-1]["total_amount"], parts, delta=0.01)
		rows = compare({"old": est.name, "new": second.name})[1]
		self.assertEqual({r["status"] for r in rows[:-1]}, {"Same"})
		self.assertRaises(frappe.ValidationError, breakdown, {})

	def test_quotation_total_matches_the_approved_estimate(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		est = self._estimate()
		workflow("NXG Estimate", est.name, "Approve")
		q = frappe.get_doc({"doctype": "NXG Quotation", "enquiry": self.enquiry, "estimate": est.name, "customer_name": "_Test Est"}).insert()
		self.assertAlmostEqual(q.total_list, est.total_selling, delta=0.05)
		self.assertAlmostEqual(q.total_cost, est.total_cost, delta=0.05)

	def test_opening_description_is_kept_and_printed_on_the_boq(self):
		est = self._estimate()
		est.items[0].description = "Sliding window, lounge, fly screen"
		est.save()
		est.reload()
		self.assertEqual(est.items[0].description, "Sliding window, lounge, fly screen")
		est.save()  # a recalculation keeps what was typed
		self.assertEqual(est.items[0].description, "Sliding window, lounge, fly screen")
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG BOQ", "html"), {"doc": est})
		self.assertIn("<th>Description</th>", html)
		self.assertIn("Sliding window, lounge, fly screen", html)

	def test_print_groups_the_materials_under_each_configuration_title(self):
		est = self._estimate()
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Estimate Sheet", "html"), {"doc": est})
		titles = []
		for m in est.materials:
			if m.configuration_title not in titles:
				titles.append(m.configuration_title)
		self.assertTrue(titles and all(titles))
		positions = [html.index(f"<b>{t}</b>") for t in titles]
		self.assertEqual(positions, sorted(positions))
		self.assertEqual(html.count('class="grp"'), len(titles))
		self.assertEqual(html.count('class="sub"'), len(titles))
		est.materials[0].configuration_title = ""
		loose = frappe.render_template(frappe.db.get_value("Print Format", "NXG Estimate Sheet", "html"), {"doc": est})
		self.assertIn("Materials without a configuration", loose)

	def test_opening_series_shows_on_screen_rows_and_in_print(self):
		frappe.db.set_value("NXG Project Opening", self.opening, "opening_series", "MW01")
		est = self._estimate()
		self.assertEqual({i.opening_series for i in est.items}, {"MW01"})
		self.assertTrue(est.materials and all(m.opening_series == "MW01" for m in est.materials))
		sheet = frappe.render_template(frappe.db.get_value("Print Format", "NXG Estimate Sheet", "html"), {"doc": est})
		self.assertIn("<th>Series</th>", sheet)
		self.assertIn("<td>MW01</td>", sheet)
		self.assertIn("Series MW01)", sheet)
		boq = frappe.render_template(frappe.db.get_value("Print Format", "NXG BOQ", "html"), {"doc": est})
		self.assertIn("<th>Series</th>", boq)
		self.assertIn("<td>MW01</td>", boq)

	def test_print_format_renders_the_totals(self):
		est = self._estimate()
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Estimate Sheet", "html"), {"doc": est})
		self.assertIn("Grand total", html)
		self.assertIn(est.get_formatted("grand_total"), html)

