import unittest

from thinknxg_aluworks.golive import rules as R


def ready():
	return {
		"product_systems": 2, "profiles": 10, "layout_templates": 3, "colours": 4, "calculation_rules": 5, "cost_sheets": 1,
		"profiles_no_item": 0, "hardware_no_item": 0, "glass_no_item": 0, "profiles_no_bar": 0,
		"qc_templates": {"Fabrication": 1, "Final": 1}, "require_fabrication_qc": True, "require_final_qc": True,
		"warranty_terms": 1, "service_item": "SVC", "roles_without_users": [],
		"companies": [{"name": "Acme", "tax_id": "100123456700003", "has_profile": True, "country": "United Arab Emirates", "scheme": "UAE PINT AE",
					   "has_default_template": True, "has_warehouse": True}],
	}


def levels(results):
	return [x["level"] for x in results]


def find(results, text):
	return [x for x in results if text in x["label"]]


class TestEvaluate(unittest.TestCase):
	def test_a_complete_set_up_is_ready(self):
		r = R.evaluate(ready())
		self.assertEqual(set(levels(r)), {"Pass"})
		self.assertTrue(R.summarise(r)["ready"])

	def test_nothing_set_up_fails(self):
		r = R.evaluate({})
		s = R.summarise(r)
		self.assertFalse(s["ready"])
		self.assertGreater(s["fail"], 5)

	def test_missing_masters_fail(self):
		f = ready()
		f["product_systems"] = 0
		f["cost_sheets"] = 0
		r = R.evaluate(f)
		self.assertEqual(find(r, "Product systems")[0]["level"], "Fail")
		self.assertEqual(find(r, "cost sheets")[0]["level"], "Fail")

	def test_missing_colours_only_warn(self):
		f = ready()
		f["colours"] = 0
		self.assertEqual(find(R.evaluate(f), "Colours")[0]["level"], "Warn")

	def test_items_not_linked_warn_with_a_count(self):
		f = ready()
		f["profiles_no_item"] = 3
		x = find(R.evaluate(f), "Profiles linked")[0]
		self.assertEqual(x["level"], "Warn")
		self.assertIn("3 profiles", x["detail"])

	def test_missing_bar_length_warns(self):
		f = ready()
		f["profiles_no_bar"] = 2
		self.assertEqual(find(R.evaluate(f), "bar length")[0]["level"], "Warn")

	def test_qc_template_missing_fails_when_the_gate_is_on(self):
		f = ready()
		f["qc_templates"] = {"Fabrication": 0, "Final": 1}
		self.assertEqual(find(R.evaluate(f), "Fabrication QC")[0]["level"], "Fail")

	def test_qc_template_missing_warns_when_the_gate_is_off(self):
		f = ready()
		f["qc_templates"] = {"Fabrication": 0, "Final": 1}
		f["require_fabrication_qc"] = False
		self.assertEqual(find(R.evaluate(f), "Fabrication QC")[0]["level"], "Warn")

	def test_service_settings_warn(self):
		f = ready()
		f["warranty_terms"] = 0
		f["service_item"] = None
		r = R.evaluate(f)
		self.assertEqual(find(r, "Warranty terms")[0]["level"], "Warn")
		self.assertEqual(find(r, "chargeable")[0]["level"], "Warn")

	def test_company_without_tax_profile_fails(self):
		f = ready()
		f["companies"][0]["has_profile"] = False
		self.assertEqual(find(R.evaluate(f), "Tax Profile")[0]["level"], "Fail")

	def test_company_without_tax_number_warns_when_a_scheme_is_set(self):
		f = ready()
		f["companies"][0]["tax_id"] = ""
		self.assertEqual(find(R.evaluate(f), "tax number")[0]["level"], "Warn")

	def test_no_scheme_needs_no_tax_number(self):
		f = ready()
		f["companies"][0].update(tax_id="", scheme="None")
		self.assertEqual(find(R.evaluate(f), "tax number"), [])

	def test_company_without_template_or_warehouse_warns(self):
		f = ready()
		f["companies"][0].update(has_default_template=False, has_warehouse=False)
		r = R.evaluate(f)
		self.assertEqual(find(r, "default sales tax")[0]["level"], "Warn")
		self.assertEqual(find(r, "warehouse")[0]["level"], "Warn")

	def test_no_company_fails(self):
		f = ready()
		f["companies"] = []
		self.assertEqual(find(R.evaluate(f), "Companies")[0]["level"], "Fail")

	def test_unused_roles_warn_and_are_named(self):
		f = ready()
		f["roles_without_users"] = ["Machine Operator", "Service Engineer"]
		x = find(R.evaluate(f), "role has a user")[0]
		self.assertEqual(x["level"], "Warn")
		self.assertIn("Machine Operator", x["detail"])

	def test_each_company_is_checked(self):
		f = ready()
		f["companies"].append({"name": "Beta", "has_profile": False})
		r = R.evaluate(f)
		self.assertEqual(len(find(r, "Beta")), 3)


class TestSummary(unittest.TestCase):
	def test_counts(self):
		s = R.summarise([{"level": "Pass"}, {"level": "Warn"}, {"level": "Warn"}, {"level": "Fail"}])
		self.assertEqual((s["pass"], s["warn"], s["fail"], s["ready"]), (1, 2, 1, False))

	def test_warnings_do_not_block(self):
		self.assertTrue(R.summarise([{"level": "Warn"}])["ready"])
