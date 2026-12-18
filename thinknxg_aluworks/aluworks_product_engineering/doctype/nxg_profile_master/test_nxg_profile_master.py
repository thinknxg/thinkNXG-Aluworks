# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProfileMaster(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _profile(self, **kw):
		values = {
			"doctype": "NXG Profile Master", "profile_code": "_TP-100", "material_technology": "Aluminium",
			"profile_role": "Frame", "weight_per_metre_kg": 1.2, "standard_length_mm": 6000,
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_weight_per_bar_and_key(self):
		doc = self._profile().insert()
		self.assertAlmostEqual(doc.weight_per_bar_kg, 7.2, places=3)
		self.assertEqual(doc.unique_key, "-|_tp-100|-")

	def test_duplicate_rejected(self):
		self._profile().insert()
		self.assertRaises(frappe.DuplicateEntryError, self._profile().insert)

	def test_aluminium_requires_weight(self):
		self.assertRaises(frappe.ValidationError, self._profile(weight_per_metre_kg=0).insert)

	def _drop_unlinked_gulf_profiles(self):
		for stale in frappe.get_all("NXG Profile Master", {"brand": "Gulf Extrusions", "product_series": ["is", "not set"]}, pluck="name"):
			frappe.delete_doc("NXG Profile Master", stale, force=True)

	def test_gulf_extrusions_library_is_created_and_linked(self):
		from thinknxg_aluworks.setup import gulf_data as D, gulf_extrusions as G

		self._drop_unlinked_gulf_profiles()
		first = G.load()  # G.load commits, so an earlier run may already have created some of it
		rows = D.read_rows()
		pairs = sum(len(D.row_systems(r)) for r in rows)
		self.assertEqual(first["profiles_created"] + first["profiles_linked"] + first["profiles_skipped"], pairs)
		self.assertTrue(frappe.db.exists("Supplier", D.SUPPLIER))
		self.assertEqual(frappe.db.count("NXG Product Series", {"brand": D.BRAND}), len(D.SYSTEMS))
		system = frappe.get_doc("NXG Product System", "Gulf TB 105 Sliding")
		self.assertEqual((system.supplier, system.thermal_break, system.operation_type, system.product_category), (D.SUPPLIER, 1, "Sliding", "Window"))
		self.assertEqual(frappe.db.get_value("NXG Product System", "Gulf Vortex 70 Curtain Wall", "product_category"), "Curtain Wall")
		series = "Gulf TB 105 Sliding-GE-TB105"
		self.assertTrue(frappe.db.exists("NXG Product Series", series))
		master = frappe.get_doc("NXG Profile Master", {"profile_code": "20519", "brand": D.BRAND, "product_series": series})
		self.assertEqual((master.item, master.standard_length_mm, master.weight_per_metre_kg), ("GE-20519", 6000, 1.238))
		item = frappe.get_doc("Item", "GE-20519")
		self.assertEqual((item.stock_uom, item.item_group, item.weight_per_unit, item.supplier_items[0].supplier), ("Meter", D.ITEM_GROUP, 1.238, D.SUPPLIER))
		self.assertEqual(frappe.db.count("NXG Profile Master", {"brand": D.BRAND, "product_series": ["is", "not set"]}), 0)
		self.assertEqual(frappe.db.count("NXG Profile Master", {"brand": D.BRAND, "item": ["is", "not set"]}), 0)
		shared = next(r for r in rows if len(D.row_systems(r)) > 1)
		self.assertEqual(frappe.db.count("NXG Profile Master", {"brand": D.BRAND, "profile_code": shared["profile_code"]}), len(D.row_systems(shared)))
		self.assertEqual(len({frappe.db.get_value("NXG Profile Master", {"brand": D.BRAND, "profile_code": shared["profile_code"], "product_series": f"{D.SYSTEM_BY_KEY[k]['system_name']}-{D.SYSTEM_BY_KEY[k]['series_code']}"}, "item") for k in D.row_systems(shared)}), 1)

	def test_gulf_extrusions_load_is_safe_to_run_again_and_keeps_edits(self):
		from thinknxg_aluworks.setup import gulf_data as D, gulf_extrusions as G

		self._drop_unlinked_gulf_profiles()
		G.load()
		again = G.load()
		self.assertEqual((again["systems"], again["series"], again["items"], again["profiles_created"], again["profiles_linked"], again["profiles_updated"]), (0, 0, 0, 0, 0, 0))
		name = frappe.db.get_value("NXG Profile Master", {"profile_code": "20501", "brand": D.BRAND})
		frappe.db.set_value("NXG Profile Master", name, {"profile_role": "Mullion", "purchase_rate_per_kg": 12.5})
		G.load()
		self.assertEqual(frappe.db.get_value("NXG Profile Master", name, "profile_role"), "Mullion")
		G.load(overwrite=1)  # an explicit overwrite restores the catalogue values
		self.assertNotEqual(frappe.db.get_value("NXG Profile Master", name, "profile_role"), "Mullion")

	def test_catalogue_roles_replace_other_but_not_your_choices(self):
		from thinknxg_aluworks.setup import gulf_data as D, gulf_extrusions as G

		G.load()
		by = {r["profile_code"]: r for r in D.read_rows()}
		mine = frappe.db.get_value("NXG Profile Master", {"profile_code": "20519", "brand": D.BRAND})
		mullion = frappe.db.get_value("NXG Profile Master", {"profile_code": "18167", "brand": D.BRAND})
		frappe.db.set_value("NXG Profile Master", mine, "profile_role", "Other")
		frappe.db.set_value("NXG Profile Master", mullion, "profile_role", "Rail")  # chosen by the user
		self.assertGreaterEqual(G.apply_roles(), 1)
		self.assertEqual(frappe.db.get_value("NXG Profile Master", mine, "profile_role"), by["20519"]["profile_role"])
		self.assertEqual(frappe.db.get_value("NXG Profile Master", mullion, "profile_role"), "Rail")
		self.assertEqual(G.apply_roles(), 0)
		frappe.db.set_value("NXG Profile Master", mullion, "profile_role", by["18167"]["profile_role"])

	def test_gulf_calculation_rules_are_created_and_use_real_profiles(self):
		from thinknxg_aluworks.setup import gulf_data as D, gulf_extrusions as G, gulf_rules as R
		from thinknxg_aluworks.setup.gulf_rules_data import RULES

		G.load()
		first = R.load()
		self.assertEqual(first["missing_profiles"], [])
		self.assertEqual(first["created"] + first["skipped"], sum(len(v) for v in RULES.values()))
		again = R.load()
		self.assertEqual((again["created"], again["skipped"]), (0, sum(len(v) for v in RULES.values())))
		rule = frappe.get_doc("NXG Calculation Rule", {"product_system": "Gulf Sliding 105-125", "applies_to": "Sliding Left", "disabled": 0})
		self.assertEqual(rule.product_series, "Gulf Sliding 105-125-GE-SL105")
		self.assertEqual({c.constant_name: c.value for c in rule.constants}, {"overlap": 40, "glass_deduction": 62})
		self.assertEqual([l.profile_code for l in rule.lines if l.component_kind == "Profile"], ["11279", "13013", "13011", "11279"])
		self.assertEqual(frappe.db.get_value("NXG Profile Master", {"profile_code": "13011", "brand": D.BRAND}, "profile_role"), "Sash")

	def test_gulf_accessories_are_items_and_rules_use_them(self):
		from thinknxg_aluworks.setup import gulf_extrusions as G, gulf_rules as R
		from thinknxg_aluworks.setup.gulf_accessories_data import ACCESSORIES, item_code

		G.load()
		R.load()
		for ref, _name, _uom, _kind in ACCESSORIES:
			self.assertTrue(frappe.db.exists("Item", item_code(ref)), ref)
		self.assertEqual(frappe.db.get_value("Item", item_code("EPDM-20503-3"), "stock_uom"), "Meter")
		self.assertEqual(frappe.db.get_value("Item", item_code("CA-20503"), "stock_uom"), "Nos")
		# a rule loaded before the accessory lines existed: they are added, and nothing you edited is touched
		name = frappe.db.get_value("NXG Calculation Rule", {"product_system": "Gulf Montana TB 120 Sliding", "applies_to": "Sliding Left", "disabled": 0})
		doc = frappe.get_doc("NXG Calculation Rule", name)
		doc.set("lines", [l for l in doc.lines if l.component_kind != "Accessory"])
		doc.lines[0].description = "My own wording"
		doc.save()
		self.assertGreaterEqual(R.add_accessory_lines(), 11)
		doc.reload()
		self.assertEqual(doc.lines[0].description, "My own wording")
		self.assertEqual(len([l for l in doc.lines if l.component_kind == "Accessory"]), 11)
		self.assertEqual(R.add_accessory_lines(), 0)
		# a profile line a newer version added (the Montana interlock) is appended when the rule lacks it
		right = frappe.get_doc("NXG Calculation Rule", frappe.db.get_value("NXG Calculation Rule", {"product_system": "Gulf Montana TB 120 Sliding", "applies_to": "Sliding Right", "disabled": 0}))
		right.set("lines", [l for l in right.lines if l.profile_code != "22153"])
		right.save()
		self.assertEqual(R.add_missing_lines(), 1)
		right.reload()
		self.assertIn("22153", [l.profile_code for l in right.lines])
		self.assertEqual(R.add_missing_lines(), 0)
		# the fly_screen constant is added to a rule that lacks it, and the fly screen brush line with it
		frame = frappe.get_doc("NXG Calculation Rule", frappe.db.get_value("NXG Calculation Rule", {"product_system": "Gulf Sliding 105-125", "applies_to": "Frame", "disabled": 0}))
		frame.set("constants", [c for c in frame.constants if c.constant_name != "fly_screen"])
		frame.set("lines", [l for l in frame.lines if l.condition != "fly_screen == 1"])
		frame.save()
		self.assertEqual(R.add_missing_lines(), 1)
		frame.reload()
		self.assertIn("fly_screen", [c.constant_name for c in frame.constants])
		self.assertEqual(R.add_missing_lines(), 0)

	def test_gulf_glass_specifications_load_once_with_derived_values(self):
		from thinknxg_aluworks.setup import gulf_glass as GG, gulf_glass_data as GD
		first = GG.load()
		self.assertEqual(first["created"] + first["skipped"], len(GD.SPECS))
		for name in GD.NAMES:
			self.assertTrue(frappe.db.exists("NXG Glass Specification", name), name)
		igu = frappe.get_doc("NXG Glass Specification", "GE IGU 4T+20A+8T")
		self.assertEqual((igu.thickness_mm, igu.pane_count, igu.is_tempered), (32, 2, 1))
		self.assertEqual(frappe.db.get_value("NXG Glass Specification", "GE IGU 6T+16Ar+6T", "gas_fill"), "Argon")
		self.assertEqual(frappe.db.get_value("NXG Glass Specification", "GE Laminated 6.38 mm", "interlayer_thickness_mm"), 0.38)
		frappe.db.set_value("NXG Glass Specification", "GE Clear Float 6 mm", "purchase_rate_per_sqm", 41)
		spec = frappe.get_doc("NXG Glass Specification", "GE IGU 4T+20A+8T")
		self.assertEqual((spec.item, spec.sheet_width_mm, spec.sheet_height_mm), ("GE-GL-IGU-4T-20A-8T", 6000, 3210))
		self.assertEqual(frappe.db.get_value("Item", spec.item, ["item_group", "stock_uom"]), ("Glass", "Square Meter"))
		# a specification made without an Item or sheet size gets them; a sheet size you set is kept
		frappe.db.set_value("NXG Glass Specification", "GE Toughened 6 mm", {"item": None, "sheet_width_mm": 0, "sheet_height_mm": 0})
		frappe.db.set_value("NXG Glass Specification", "GE Toughened 8 mm", {"sheet_width_mm": 5100, "sheet_height_mm": 3300})
		GG.load()
		self.assertEqual(frappe.db.get_value("NXG Glass Specification", "GE Toughened 6 mm", ["item", "sheet_width_mm"]), ("GE-GL-TOUGHENED-6-MM", 6000))
		self.assertEqual(frappe.db.get_value("NXG Glass Specification", "GE Toughened 8 mm", "sheet_width_mm"), 5100)
		second = GG.load()
		self.assertEqual((second["created"], second["skipped"], second["filled"], second["items_created"]), (0, len(GD.SPECS), 0, 0))
		self.assertEqual(frappe.db.get_value("NXG Glass Specification", "GE Clear Float 6 mm", "purchase_rate_per_sqm"), 41)
		self.assertEqual(frappe.db.get_value("NXG Product Series", "Gulf TB 600 Hinged-GE-TB600", "max_glass_thickness_mm"), 38)

	def test_gulf_hardware_masters_load_once_and_keep_your_rating(self):
		from thinknxg_aluworks.setup import gulf_hardware as GH, gulf_hardware_data as HD
		first = GH.load()
		self.assertEqual(first["created"] + first["skipped"], len(HD.HARDWARE))
		name = frappe.db.get_value("NXG Hardware Master", {"hardware_code": "GUXSDR0100"})
		row = frappe.db.get_value("NXG Hardware Master", name, ["hardware_type", "item", "usage_basis", "max_sash_weight_kg", "brand"], as_dict=True)
		self.assertEqual((row.hardware_type, row.item, row.usage_basis, row.brand), ("Roller", "GE-ACC-GUXSDR0100", "Per Sash", "Gulf Extrusions"))
		frappe.db.set_value("NXG Hardware Master", name, {"max_sash_weight_kg": 80, "item": None})
		second = GH.load()
		self.assertEqual((second["created"], second["skipped"], second["linked"]), (0, len(HD.HARDWARE), 1))
		self.assertEqual(frappe.db.get_value("NXG Hardware Master", name, ["item", "max_sash_weight_kg"]), ("GE-ACC-GUXSDR0100", 80))

	def test_gulf_layout_templates_load_once(self):
		from thinknxg_aluworks.setup import gulf_layouts as GL, gulf_layouts_data as LD
		first = GL.load()
		self.assertEqual(first["created"] + first["skipped"], len(LD.LAYOUTS))
		doc = frappe.get_doc("NXG Layout Template", "Gulf 3x3 Curtain Wall Top Hung Centre")
		self.assertEqual((doc.product_category, doc.applicable_technology, doc.columns, doc.rows, len(doc.panels)), ("Curtain Wall", "Aluminium", 3, 3, 9))
		self.assertEqual([p.panel_type for p in doc.panels].count("Top Hung"), 1)
		frappe.db.set_value("NXG Layout Template", doc.name, "frame_face_mm", 65)
		second = GL.load()
		self.assertEqual((second["created"], second["skipped"]), (0, len(LD.LAYOUTS)))
		self.assertEqual(frappe.db.get_value("NXG Layout Template", doc.name, "frame_face_mm"), 65)

	def test_gulf_rule_corrections_apply_only_to_unedited_old_lines(self):
		from thinknxg_aluworks.setup import gulf_rules as R
		name = frappe.db.get_value("NXG Calculation Rule", {"product_system": "Gulf Hinged 45", "applies_to": "Horizontal Transom", "disabled": 0})
		doc = frappe.get_doc("NXG Calculation Rule", name)
		doc.lines[0].length_formula, doc.lines[0].qty_formula = "CW", "ROWS - 1"  # as an earlier version generated it
		doc.save()
		sash = frappe.get_doc("NXG Calculation Rule", frappe.db.get_value("NXG Calculation Rule", {"product_system": "Gulf TB 600 Hinged", "applies_to": "Horizontal Transom", "disabled": 0}))
		sash.lines[0].length_formula, sash.lines[0].qty_formula = "CW - 10", "ROWS - 1"  # edited by the user: must stay
		sash.save()
		self.assertGreaterEqual(R.correct_rules(), 1)
		doc.reload(); sash.reload()
		self.assertEqual((doc.lines[0].length_formula, doc.lines[0].qty_formula), ("(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS"))
		self.assertEqual((sash.lines[0].length_formula, sash.lines[0].qty_formula), ("CW - 10", "ROWS - 1"))
		self.assertEqual(R.correct_rules(), 0)

	def test_profiles_loaded_before_series_existed_get_linked(self):
		from thinknxg_aluworks.setup import gulf_data as D, gulf_extrusions as G

		for stale in frappe.get_all("NXG Profile Master", {"profile_code": "20501", "brand": D.BRAND}, pluck="name"):
			frappe.delete_doc("NXG Profile Master", stale, force=True)  # G.load commits, so earlier runs leave data behind
		doc = frappe.get_doc({"doctype": "NXG Profile Master", "profile_code": "20501", "material_technology": "Aluminium", "profile_role": "Frame",
							  "brand": D.BRAND, "weight_per_metre_kg": 2.488, "standard_length_mm": 6000}).insert()
		G.load()
		self.assertEqual(frappe.db.get_value("NXG Profile Master", doc.name, "product_series"), "Gulf Montana TB 120 Sliding-GE-MT120")
		self.assertEqual(frappe.db.get_value("NXG Profile Master", doc.name, "item"), "GE-20501")
		self.assertEqual(frappe.db.count("NXG Profile Master", {"brand": D.BRAND, "profile_code": "20501"}), 1)

	def test_cost_fields_are_permlevel_1(self):
		meta = frappe.get_meta("NXG Profile Master")
		self.assertEqual(meta.get_field("purchase_rate_per_kg").permlevel, 1)
		self.assertEqual(meta.get_field("purchase_rate_per_metre").permlevel, 1)
