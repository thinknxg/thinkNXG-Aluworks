# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGCalculationRule(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _rule(self, **kw):
		values = {
			"doctype": "NXG Calculation Rule", "rule_name": "_Test Rule", "product_system": "SAMPLE Aluminium Sliding Window",
			"applies_to": "Horizontal Transom", "lines": [{"component_kind": "Profile", "profile_role": "Transom", "length_formula": "CW", "qty_formula": "ROWS - 1"}],
		}
		values.update(kw)
		return frappe.get_doc(values)

	def setUp(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		frappe.db.delete("NXG Calculation Rule", {"rule_name": "_Test Rule"})

	def test_formula_validated_on_save(self):
		bad = self._rule(lines=[{"component_kind": "Profile", "profile_role": "Frame", "length_formula": "W + nope"}])
		self.assertRaises(frappe.ValidationError, bad.insert)

	def test_series_must_belong_to_system(self):
		self.assertRaises(frappe.ValidationError, self._rule(product_series="SAMPLE uPVC Casement Window-C1").insert)

	def test_one_active_rule_per_scope(self):
		self._rule().insert()
		self.assertRaises(frappe.DuplicateEntryError, self._rule(rule_name="_Test Rule").insert)
		self._rule(disabled=1).insert()
