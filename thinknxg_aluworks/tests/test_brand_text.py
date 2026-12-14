import os
import re
import unittest

APP_DIR = os.path.dirname(os.path.dirname(__file__))


class TestBrandText(unittest.TestCase):
	def test_rebrand(self):
		from thinknxg_aluworks.setup.brand_text import rebrand

		self.assertEqual(rebrand("Frappe Framework Version"), "thinkNXG Framework Version")
		self.assertEqual(rebrand("Sent via ERPNext"), "Sent via thinkNXG ERP")
		self.assertEqual(rebrand("Frappe HR and Frappe Cloud"), "thinkNXG HR and thinkNXG Cloud")
		self.assertEqual(rebrand("https://frappe.io/support"), "https://thinknxg.com/thinkdesk")
		self.assertEqual(rebrand("thinkNXG ERP"), "thinkNXG ERP")
		self.assertEqual(rebrand(""), "")
		self.assertIsNone(rebrand(None))

	def test_the_script_uses_the_same_names(self):
		from thinknxg_aluworks.setup.brand_text import REPLACEMENTS

		with open(os.path.join(APP_DIR, "public", "js", "thinknxg_brand.js"), encoding="utf-8") as handle:
			script = handle.read()
		for old, new in REPLACEMENTS:
			self.assertIn(f'["{old}", "{new}"]', script)

	def test_identifiers_are_not_renamed(self):
		from thinknxg_aluworks.setup import brand_text

		# only display text goes through rebrand(); package and DocType names never do
		self.assertEqual(brand_text.rebrand("frappe.model.document"), "frappe.model.document")
		self.assertEqual(brand_text.rebrand("erpnext.stock.utils"), "erpnext.stock.utils")

	def test_the_script_is_loaded_by_the_app(self):
		with open(os.path.join(APP_DIR, "hooks.py"), encoding="utf-8") as handle:
			hooks = handle.read()
		self.assertIn("js/thinknxg_brand.js", hooks)
		self.assertRegex(hooks, r"boot_session")
