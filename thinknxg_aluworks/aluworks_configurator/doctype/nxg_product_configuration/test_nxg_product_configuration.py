# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProductConfiguration(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def setUp(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		self.company = frappe.defaults.get_defaults().company
		enq = frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": self.company, "customer_name": "_Test Cfg", "mobile_no": "+96890000009",
				"project_name": "_Test Cfg Project", "project_type": "Residential", "material_type": "Aluminium",
			}
		).insert()
		self.enquiry = enq.name
		self.opening = self._opening("W1", 1800, 1200)

	def _opening(self, ref, width, height):
		return frappe.get_doc(
			{"doctype": "NXG Project Opening", "enquiry": self.enquiry, "opening_ref": ref, "floor": "1", "product_category": "Window", "width_mm": width, "height_mm": height}
		).insert().name

	def _config(self, opening=None, **kw):
		values = {
			"doctype": "NXG Product Configuration", "project_opening": opening or self.opening,
			"product_system": "SAMPLE Aluminium Sliding Window", "product_series": "SAMPLE Aluminium Sliding Window-S1",
			"layout_template": "2 Panel Sliding", "glass_specification": "SAMPLE 6mm Clear",
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_defaults_from_opening_and_components(self):
		cfg = self._config().insert()
		self.assertEqual((cfg.width_mm, cfg.height_mm, cfg.version), (1800, 1200, 1))
		self.assertTrue(cfg.components)
		self.assertEqual(cfg.status, "Configured")
		self.assertEqual(cfg.unresolved_count, 0)
		glass = [c for c in cfg.components if c.component_kind == "Glass"]
		self.assertEqual(len(glass), 2)
		self.assertTrue(cfg.geometry_json)

	def test_a_typed_quantity_is_kept_when_the_configuration_is_calculated_again(self):
		cfg = self._config().insert()
		glass = [c for c in cfg.components if c.component_kind == "Glass"]
		auto = glass[0].qty
		self.assertEqual((glass[0].calc_qty, glass[0].qty_edited), (auto, 0))
		row = [c for c in cfg.components if c.component_kind == "Glass"][0]
		other = [c for c in cfg.components if c is not row]
		before = [(c.description, c.qty) for c in other]
		row.qty = auto + 3
		cfg.save()
		cfg.reload()
		again = [c for c in cfg.components if c.component_kind == "Glass"][0]
		self.assertEqual((again.qty, again.calc_qty, again.qty_edited), (auto + 3, auto, 1))
		self.assertEqual([(c.description, c.qty) for c in cfg.components if c.name != again.name], before)  # nothing else moves
		cfg.width_mm = 2000
		cfg.save()
		cfg.reload()
		resized = [c for c in cfg.components if c.component_kind == "Glass"][0]
		self.assertEqual((resized.qty, resized.qty_edited), (auto + 3, 1))  # kept through a recalculation
		resized.qty = resized.calc_qty
		cfg.save()
		cfg.reload()
		self.assertEqual([c.qty_edited for c in cfg.components if c.component_kind == "Glass"][0], 0)  # typing the calculated value returns to automatic

	def test_a_negative_typed_quantity_is_refused(self):
		cfg = self._config().insert()
		cfg.components[0].qty = -1
		self.assertRaises(frappe.ValidationError, cfg.save)

	def test_a_new_version_keeps_the_typed_quantities(self):
		from thinknxg_aluworks.api.configurator import new_version

		cfg = self._config().insert()
		row = [c for c in cfg.components if c.component_kind == "Glass"][0]
		row.qty = row.qty + 2
		cfg.save()
		copy = new_version(cfg.name)
		copy.insert()
		self.assertEqual([c.qty for c in copy.components if c.component_kind == "Glass"][0], row.qty)

	def test_title_follows_the_opening_number_and_components_carry_it(self):
		cfg = self._config().insert()
		number = frappe.db.get_value("NXG Project Opening", cfg.project_opening, "opening_ref")
		self.assertEqual(cfg.title, f"{number} v1")
		self.assertTrue(cfg.components)
		self.assertEqual({c.configuration_title for c in cfg.components}, {cfg.title})
		self.assertEqual(cfg.opening_ref, number)

	def test_print_format_includes_elevation_and_checks(self):
		cfg = self._config().insert()
		self.assertIn("<svg", cfg.print_elevation())
		html = frappe.render_template(frappe.db.get_value("Print Format", "NXG Configuration Sheet", "html"), {"doc": cfg})
		self.assertIn("Elevation and Checks", html)
		self.assertIn("<svg", html)
		self.assertIn("Passed", html)
		self.assertIn("P1", html)

	def _finish_sheet(self, rows):
		sheet = frappe.get_doc({
			"doctype": "NXG Cost Sheet", "sheet_name": "_Test Cfg Finish Sheet", "company": self.company, "valid_from": frappe.utils.today(),
			"currency": frappe.db.get_value("Company", self.company, "default_currency"),
			"rates": [{"rate_for": "Glass", "glass_specification": "SAMPLE 6mm Clear", "rate_basis": "Per m2", "rate": 5}], "finish_rates": rows,
		}).insert()
		sheet.submit()
		return sheet

	def test_components_show_finish_rates_by_profile_type(self):
		finish = "SAMPLE Black RAL 9005"
		sheet = self._finish_sheet([{"colour_finish": finish, "rate_basis": "Per Kg", "rate": 1.5}, {"colour_finish": finish, "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.7}])
		cfg = self._config(colour_finish=finish).insert()
		profiles = [c for c in cfg.components if c.component_kind == "Profile"]
		frames = [c for c in profiles if c.profile_role == "Frame"]
		self.assertTrue(frames)
		for c in frames:
			self.assertEqual((c.colour_finish, c.finish_type, c.finish_rate, c.finish_basis), (finish, "Powder Coating", 0.7, "Per Metre"))
			self.assertIn(sheet.name, c.finish_rate_source)
		for c in profiles:
			if c.profile_role in ("Gasket", "Reinforcement"):
				self.assertFalse(c.finish_rate)
				self.assertFalse(c.colour_finish)
			elif c.profile_role != "Frame" and not frappe.db.get_value("NXG Profile Master", c.profile, "colour_finish"):
				self.assertEqual((c.finish_rate, c.finish_basis), (1.5, "Per Kg"))
		self.assertTrue(all(not c.finish_rate and not c.colour_finish for c in cfg.components if c.component_kind != "Profile"))

	def test_no_finish_means_no_finish_rate(self):
		self._finish_sheet([{"colour_finish": "SAMPLE Black RAL 9005", "rate_basis": "Per Kg", "rate": 1.5}])
		cfg = self._config().insert()
		self.assertTrue(all(not c.finish_rate and not c.colour_finish for c in cfg.components))

	def test_a_changed_sheet_rate_shows_on_an_open_draft_but_not_on_an_approved_configuration(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		finish = "SAMPLE Black RAL 9005"
		sheet = self._finish_sheet([{"colour_finish": finish, "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.7}])
		cfg = self._config(colour_finish=finish).insert()
		row = frappe.db.get_value("NXG Cost Sheet Finish Rate", {"parent": sheet.name, "profile_role": "Frame"})
		frappe.db.set_value("NXG Cost Sheet Finish Rate", row, "rate", 0.9)  # a test shortcut: submitted sheets are changed through a new sheet
		draft = frappe.get_doc("NXG Product Configuration", cfg.name)
		draft.run_method("onload")
		self.assertTrue(all(c.finish_rate == 0.9 for c in draft.components if c.profile_role == "Frame" and c.component_kind == "Profile"))
		workflow("NXG Product Configuration", cfg.name, "Approve")
		locked = frappe.get_doc("NXG Product Configuration", cfg.name)
		locked.run_method("onload")
		self.assertTrue(all(c.finish_rate == 0.7 for c in locked.components if c.profile_role == "Frame" and c.component_kind == "Profile"))

	def test_out_of_limit_size_is_an_error(self):
		self.assertRaises(frappe.ValidationError, self._config(width_mm=5000).insert)

	def test_technology_mismatch_layout_rejected(self):
		layout = frappe.get_doc({"doctype": "NXG Layout Template", "template_name": "_Test uPVC Only", "applicable_technology": "uPVC", "columns": 1, "rows": 1,
								 "panels": [{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}]}).insert()
		self.assertRaises(frappe.ValidationError, self._config(layout_template=layout.name).insert)

	def test_approve_supersedes_and_updates_opening(self):
		from thinknxg_aluworks.api.configurator import new_version
		from thinknxg_aluworks.workflows.service import apply as workflow

		first = self._config().insert()
		workflow("NXG Product Configuration", first.name, "Approve")
		self.assertEqual(frappe.db.get_value("NXG Project Opening", self.opening, "active_configuration"), first.name)
		locked = frappe.get_doc("NXG Product Configuration", first.name)
		locked.width_mm = 1700
		self.assertRaises(frappe.ValidationError, locked.save)
		second = new_version(first.name)
		second.insert()
		self.assertEqual(second.version, 2)
		workflow("NXG Product Configuration", second.name, "Approve")
		self.assertEqual(frappe.db.get_value("NXG Product Configuration", first.name, "status"), "Superseded")
		self.assertEqual(frappe.db.get_value("NXG Project Opening", self.opening, "active_configuration"), second.name)

	def test_unresolved_blocks_approval(self):
		from thinknxg_aluworks.workflows.service import apply as workflow

		cfg = self._config(glass_specification=None).insert()
		self.assertEqual(cfg.status, "Draft")
		self.assertRaises(frappe.ValidationError, workflow, "NXG Product Configuration", cfg.name, "Approve")

	def test_preview_does_not_save(self):
		from thinknxg_aluworks.api.configurator import preview_configuration

		before = frappe.db.count("NXG Product Configuration")
		res = preview_configuration(self._config(width_mm=1800, height_mm=1200).as_dict())
		self.assertEqual(res["errors"], [])
		self.assertIn("<svg", res["svg"])
		self.assertEqual(frappe.db.count("NXG Product Configuration"), before)

	def test_bulk_create_skips_existing_and_out_of_limit(self):
		from thinknxg_aluworks.api.configurator import create_configurations

		self._config().insert()
		small = self._opening("W2", 1500, 1000)
		self._opening("W3", 9000, 1000)
		out = create_configurations(self.enquiry, "SAMPLE Aluminium Sliding Window", "SAMPLE Aluminium Sliding Window-S1", "2 Panel Sliding", None, "SAMPLE 6mm Clear")
		self.assertEqual(out["created"] and len(out["created"]), 1)
		self.assertEqual(len(out["skipped"]), 2)
		self.assertTrue(frappe.db.exists("NXG Product Configuration", {"project_opening": small}))

	def test_panel_type_change_is_saved_and_copied_to_a_new_version(self):
		import json

		from thinknxg_aluworks.api.configurator import new_version

		cfg = self._config(panel_overrides=[{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}]).insert()
		types = {p["index"]: p["type"] for p in json.loads(cfg.geometry_json)["panels"]}
		self.assertEqual(types[1], "Fixed")
		self.assertTrue(all(c.panel_type == "Fixed" for c in cfg.components if c.panel_no == 1))
		self.assertEqual(len(new_version(cfg.name).panel_overrides), 1)

	def test_panel_type_change_outside_the_grid_is_an_error(self):
		cfg = self._config(panel_overrides=[{"row_no": 3, "col_no": 1, "panel_type": "Fixed"}])
		self.assertRaises(frappe.ValidationError, cfg.insert)

	def test_drawing_edit_returns_sizes_and_preview_without_saving(self):
		from thinknxg_aluworks.api.configurator import editor_config_edit

		before = frappe.db.count("NXG Product Configuration")
		doc = self._config(width_mm=1800, height_mm=1200).as_dict()
		out = editor_config_edit(doc, {"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		self.assertEqual(out["errors"], [])
		self.assertEqual([d["axis"] for d in out["divisions"]], ["Column"])
		self.assertEqual(out["preview"]["errors"], [])
		self.assertIn("<svg", out["preview"]["svg"])
		self.assertEqual(frappe.db.count("NXG Product Configuration"), before)

	def test_dragged_sizes_are_saved_with_the_configuration(self):
		import json

		from thinknxg_aluworks.api.configurator import editor_config_edit

		edit = editor_config_edit(self._config(width_mm=1800, height_mm=1200).as_dict(), {"type": "move_divider", "axis": "Column", "k": 1, "delta_mm": 100})
		cfg = self._config(divisions=edit["divisions"]).insert()
		widths = json.loads(cfg.geometry_json)["col_widths"]
		self.assertEqual(widths[0], edit["preview"]["geometry"]["col_widths"][0])
		self.assertNotEqual(widths[0], widths[1])

	def test_drawing_edit_is_refused_on_a_locked_configuration(self):
		from thinknxg_aluworks.api.configurator import editor_config_edit
		from thinknxg_aluworks.workflows.service import apply as workflow

		cfg = self._config().insert()
		workflow("NXG Product Configuration", cfg.name, "Approve")
		out = editor_config_edit(frappe.get_doc("NXG Product Configuration", cfg.name).as_dict(), {"type": "reset_all"})
		self.assertTrue(out["errors"])
		self.assertNotIn("divisions", out)

	def _template_payload(self, **kw):
		cfg = self._config(**kw).insert()
		return cfg, frappe.as_json(cfg.as_dict())

	def test_save_a_template_and_load_it_into_a_new_configuration(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, payload = self._template_payload(colour_finish="SAMPLE Black RAL 9005")
		name = api.save_template(payload, "_Test Tpl Sliding", "Two panel sliding window")
		tpl = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual((tpl.product_system, tpl.layout_template, tpl.colour_finish, tpl.width_mm, tpl.height_mm),
						 (cfg.product_system, cfg.layout_template, "SAMPLE Black RAL 9005", 1800, 1200))
		self.assertEqual(len(tpl.components), len(cfg.components))
		other = self._opening("W9", 2400, 1500)
		loaded = frappe.get_doc("NXG Product Configuration", api.new_configuration_from_template(name, other, width_mm=2400, height_mm=1500))
		self.assertEqual(loaded.from_template, name)
		self.assertEqual((loaded.width_mm, loaded.height_mm, loaded.colour_finish), (2400, 1500, "SAMPLE Black RAL 9005"))
		self.assertEqual(loaded.status, "Configured")
		frame = lambda c: sorted(x.length_mm for x in c.components if x.profile_role == "Frame")
		self.assertNotEqual(frame(loaded), frame(cfg))  # dimensions follow the new size
		again = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual((again.width_mm, again.height_mm, len(again.components)), (1800, 1200, len(cfg.components)))  # the template is untouched

	def test_loading_applies_the_size_finish_and_glass_changes_and_finish_rates(self):
		from thinknxg_aluworks.api import configurator as api

		finish = "SAMPLE Black RAL 9005"
		self._finish_sheet([{"colour_finish": finish, "rate_basis": "Per Kg", "rate": 1.5}, {"colour_finish": finish, "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.7}])
		cfg, payload = self._template_payload(colour_finish=finish)
		name = api.save_template(payload, "_Test Tpl Finish")
		res = api.get_template(name, self.opening)
		frames = [c for c in res["components"] if c["component_kind"] == "Profile" and c["profile_role"] == "Frame"]
		self.assertTrue(frames)
		self.assertTrue(all(c["finish_rate"] == 0.7 and c["finish_basis"] == "Per Metre" for c in frames))
		self.assertFalse(res["changed_since_saved"])
		created = frappe.get_doc("NXG Product Configuration", api.new_configuration_from_template(name, self.opening, colour_finish="SAMPLE White RAL 9016"))
		self.assertEqual(created.colour_finish, "SAMPLE White RAL 9016")
		self.assertTrue(all(not c.finish_rate for c in created.components if c.component_kind == "Profile"))  # no rate on the sheet for this finish

	def test_a_template_that_no_longer_matches_the_masters_is_flagged(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, payload = self._template_payload()
		name = api.save_template(payload, "_Test Tpl Drift")
		row = frappe.get_doc("NXG Configuration Template", name).components[0]
		frappe.db.set_value("NXG Configuration Component", row.name, "calc_qty", (row.qty or 1) + 5)  # the quantity the masters gave when it was saved
		self.assertTrue(api.get_template(name)["changed_since_saved"])

	def _glass_row(self, tpl):
		return [c for c in tpl.components if c.component_kind == "Glass"][0]

	def test_a_quantity_typed_into_a_template_is_kept_and_applied_when_it_is_loaded(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, payload = self._template_payload()
		name = api.save_template(payload, "_Test Tpl Typed Qty")
		tpl = frappe.get_doc("NXG Configuration Template", name)
		glass = self._glass_row(tpl)
		auto = glass.qty
		self.assertEqual((glass.calc_qty, glass.qty_edited), (auto, 0))
		glass.qty = auto + 3
		tpl.save()
		again = frappe.get_doc("NXG Configuration Template", name)  # reopened
		self.assertEqual((self._glass_row(again).qty, self._glass_row(again).calc_qty, self._glass_row(again).qty_edited), (auto + 3, auto, 1))
		self.assertEqual(sum(c.qty_edited for c in again.components), 1)  # nothing else changed
		again.width_mm = 2000  # a recalculation at another size keeps it
		again.save()
		self.assertEqual(self._glass_row(again).qty, auto + 3)
		res = api.get_template(name, self.opening)
		self.assertFalse(res["changed_since_saved"])  # a typed quantity is not a change in the masters
		self.assertEqual([c["qty"] for c in res["components"] if c["component_kind"] == "Glass"][0], auto + 3)
		created = frappe.get_doc("NXG Product Configuration", api.new_configuration_from_template(name, self.opening))
		new_glass = [c for c in created.components if c.component_kind == "Glass"][0]
		self.assertEqual((new_glass.qty, new_glass.qty_edited), (auto + 3, 1))
		self.assertEqual(sum(c.qty_edited for c in created.components), 1)  # the others follow the calculation
		again.reload()
		self.assertEqual(self._glass_row(again).qty, auto + 3)  # the template is untouched
		glass = self._glass_row(again)
		glass.qty = glass.calc_qty  # typing the calculated value returns it to automatic
		again.save()
		self.assertEqual(self._glass_row(again).qty_edited, 0)

	def _extra_rows(self, cfg):
		profile = [c for c in cfg.components if c.component_kind == "Profile"][0]
		hardware = [c for c in cfg.components if c.component_kind == "Hardware" and c.hardware][0]
		accessory = frappe._dict(item=[c for c in cfg.components if c.item][0].item)
		return [
			{"is_extra": 1, "component_kind": "Profile", "profile": profile.profile, "length_mm": 1500, "qty": 2, "description": "Extra mullion"},
			{"is_extra": 1, "component_kind": "Glass", "width_mm": 500, "height_mm": 400, "qty": 1},
			{"is_extra": 1, "component_kind": "Hardware", "hardware": hardware.hardware, "qty": 1},
			{"is_extra": 1, "component_kind": "Accessory", "item": accessory.item, "qty": 4},
		]

	def test_extra_components_are_added_by_hand_and_kept_through_recalculation(self):
		cfg = self._config().insert()
		calculated = len(cfg.components)
		before = (cfg.total_components, cfg.profile_length_m, cfg.glass_area_sqm)
		for row in self._extra_rows(cfg):
			cfg.append("components", row)
		cfg.save()
		extras = [c for c in cfg.components if c.is_extra]
		self.assertEqual((len(cfg.components), len(extras)), (calculated + 4, 4))
		self.assertTrue(all(c.element == "Extra" and c.resolved and c.qty_edited == 0 and c.calc_qty == c.qty for c in extras))
		self.assertEqual(sorted(c.component_kind for c in extras), ["Accessory", "Glass", "Hardware", "Profile"])
		self.assertTrue(all(c.item for c in extras if c.component_kind in ("Profile", "Hardware", "Accessory")))  # the item comes from the master
		glass = [c for c in extras if c.component_kind == "Glass"][0]
		self.assertEqual(glass.area_sqm, 0.2)
		self.assertEqual(cfg.total_components, before[0] + 4)
		self.assertAlmostEqual(cfg.profile_length_m, before[1] + 3.0, places=3)
		self.assertAlmostEqual(cfg.glass_area_sqm, before[2] + 0.2, places=3)
		again = frappe.get_doc("NXG Product Configuration", cfg.name)  # reopened
		self.assertEqual(len([c for c in again.components if c.is_extra]), 4)
		again.width_mm = 2000  # the calculated rows follow the new size, the extras stay
		again.save()
		self.assertEqual((len(again.components), len([c for c in again.components if c.is_extra])), (calculated + 4, 4))
		self.assertEqual([c.length_mm for c in again.components if c.is_extra and c.component_kind == "Profile"], [1500])
		draft = __import__("thinknxg_aluworks.api.configurator", fromlist=["x"]).new_version(cfg.name)
		self.assertEqual(len([c for c in draft.components if c.is_extra]), 4)  # a new version keeps them
		again.set("components", [c for c in again.components if not (c.is_extra and c.component_kind == "Hardware")])
		again.save()
		self.assertEqual(len([c for c in again.components if c.is_extra]), 3)  # an extra row can be removed

	def test_an_extra_component_must_be_complete(self):
		cfg = self._config().insert()
		for bad in ({"component_kind": "Profile", "qty": 1, "length_mm": 100}, {"component_kind": "Profile", "profile": cfg.components[0].profile, "qty": 1},
					{"component_kind": "Glass", "qty": 1, "width_mm": 500}, {"component_kind": "Accessory", "qty": 1},
					{"component_kind": "Accessory", "item": [c for c in cfg.components if c.item][0].item, "qty": 0}, {"qty": 1}):
			doc = frappe.get_doc("NXG Product Configuration", cfg.name)
			doc.append("components", dict(bad, is_extra=1))
			self.assertRaises(frappe.ValidationError, doc.save)

	def test_extra_components_belong_to_a_template_and_come_with_it(self):
		from thinknxg_aluworks.api import configurator as api

		cfg = self._config().insert()
		for row in self._extra_rows(cfg)[:2]:
			cfg.append("components", row)
		cfg.save()
		name = api.save_template(frappe.as_json(cfg.as_dict()), "_Test Tpl Extra")  # a template saved from a configuration keeps its extras
		tpl = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual(sorted(c.component_kind for c in tpl.components if c.is_extra), ["Glass", "Profile"])
		tpl.append("components", self._extra_rows(cfg)[3])  # and one is added in the template itself
		tpl.save()
		tpl = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual(len([c for c in tpl.components if c.is_extra]), 3)
		tpl.height_mm = 1400
		tpl.save()
		self.assertEqual(len([c for c in tpl.components if c.is_extra]), 3)  # recalculated, extras kept
		res = api.get_template(name, self.opening)
		self.assertEqual(len([c for c in res["components"] if c.get("is_extra")]), 3)
		self.assertFalse(res["changed_since_saved"])  # extras are not a change in the masters
		created = frappe.get_doc("NXG Product Configuration", api.new_configuration_from_template(name, self.opening))
		self.assertEqual(sorted(c.component_kind for c in created.components if c.is_extra), ["Accessory", "Glass", "Profile"])
		self.assertEqual(len(created.components) - 3, len(cfg.components) - 2)  # the calculated rows are the same set

	def test_quantities_typed_on_the_configuration_travel_with_its_template(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, _payload = self._template_payload()
		glass = [c for c in cfg.components if c.component_kind == "Glass"][0]
		auto = glass.qty
		glass.qty = auto + 2
		cfg.save()
		name = api.save_template(frappe.as_json(cfg.as_dict()), "_Test Tpl From Typed")
		tpl = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual((self._glass_row(tpl).qty, self._glass_row(tpl).qty_edited), (auto + 2, 1))

	def test_template_names_updates_and_validation(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, payload = self._template_payload()
		name = api.save_template(payload, "_Test Tpl A", "first")
		self.assertRaises(frappe.ValidationError, api.save_template, payload, name)  # a new template cannot reuse a name
		self.assertRaises(frappe.ValidationError, api.save_template, payload, "_Test Tpl Missing", None, 1)  # nothing to update
		changed = frappe.parse_json(payload)
		changed["width_mm"] = 2000
		api.save_template(frappe.as_json(changed), name, None, 1)
		tpl = frappe.get_doc("NXG Configuration Template", name)
		self.assertEqual((tpl.width_mm, tpl.description), (2000, "first"))
		changed["width_mm"] = 9000  # outside the series limits
		self.assertRaises(frappe.ValidationError, api.save_template, frappe.as_json(changed), name, None, 1)
		self.assertEqual(frappe.db.get_value("NXG Configuration Template", name, "width_mm"), 2000)

	def test_duplicate_rename_delete_and_disable(self):
		from thinknxg_aluworks.api import configurator as api

		cfg, payload = self._template_payload()
		name = api.save_template(payload, "_Test Tpl B")
		copy = api.duplicate_template(name, "_Test Tpl B Copy")
		self.assertEqual(len(frappe.get_doc("NXG Configuration Template", copy).components), len(cfg.components))
		self.assertRaises(frappe.ValidationError, api.duplicate_template, name, copy)
		renamed = api.rename_template(copy, "_Test Tpl B Renamed")
		self.assertEqual(renamed, "_Test Tpl B Renamed")
		self.assertFalse(frappe.db.exists("NXG Configuration Template", copy))
		made = api.new_configuration_from_template(renamed, self.opening)
		frappe.delete_doc("NXG Configuration Template", renamed)
		self.assertFalse(frappe.db.exists("NXG Configuration Template", renamed))
		self.assertEqual(frappe.db.get_value("NXG Product Configuration", made, "from_template"), renamed)  # the configuration it made is kept
		frappe.db.set_value("NXG Configuration Template", name, "disabled", 1)
		self.assertRaises(frappe.ValidationError, api.get_template, name)
