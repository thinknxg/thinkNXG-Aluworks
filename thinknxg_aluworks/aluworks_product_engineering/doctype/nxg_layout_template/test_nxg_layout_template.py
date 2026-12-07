# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGLayoutTemplate(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_seeded_templates_and_validation(self):
		self.assertTrue(frappe.db.exists("NXG Layout Template", "2 Panel Sliding"))
		doc = frappe.get_doc({"doctype": "NXG Layout Template", "template_name": "_Test Bad", "columns": 2, "rows": 1, "panels": [{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}]})
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_preview_svg(self):
		from thinknxg_aluworks.api.configurator import get_layout_svg

		self.assertIn("<svg", get_layout_svg("2 Panel Casement"))

	def test_drawing_edit_adds_a_column_without_saving(self):
		from thinknxg_aluworks.api.configurator import editor_template_edit, preview_layout

		doc = {
			"template_name": "_Test Draw", "columns": 1, "rows": 1, "frame_face_mm": 50, "mullion_face_mm": 60,
			"panels": [{"row_no": 1, "col_no": 1, "panel_type": "Casement Left"}],
		}
		out = editor_template_edit(doc, {"type": "add_column"})
		self.assertEqual((out["errors"], out["columns"], len(out["panels"])), ([], 2, 2))
		self.assertEqual(out["preview"]["errors"], [])
		self.assertEqual(preview_layout(doc)["geometry"]["columns"], 1)
		self.assertFalse(frappe.db.exists("NXG Layout Template", "_Test Draw"))

	def test_preview_of_an_incomplete_grid_reports_errors(self):
		from thinknxg_aluworks.api.configurator import preview_layout

		out = preview_layout({"template_name": "_Test Draw", "columns": 2, "rows": 1, "panels": [{"row_no": 1, "col_no": 1, "panel_type": "Fixed"}]})
		self.assertTrue(out["errors"])
		self.assertIsNone(out["geometry"])
