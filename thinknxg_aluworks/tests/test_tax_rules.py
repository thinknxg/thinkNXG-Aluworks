import unittest

from thinknxg_aluworks.tax import rules as R


class TestCountries(unittest.TestCase):
	def test_supported_countries_and_rates(self):
		self.assertEqual(R.defaults("Oman")["rate"], 5.0)
		self.assertEqual(R.defaults("United Arab Emirates")["rate"], 5.0)
		self.assertEqual(R.defaults("Saudi Arabia")["rate"], 15.0)
		self.assertEqual(R.defaults("Bahrain")["rate"], 10.0)

	def test_unsupported_country(self):
		self.assertIsNone(R.defaults("Qatar"))
		self.assertIsNone(R.defaults(None))

	def test_each_country_has_a_scheme(self):
		for name, c in R.COUNTRIES.items():
			self.assertTrue(c["scheme"], name)


class TestPlan(unittest.TestCase):
	def test_three_sales_templates(self):
		plan = R.template_plan(5)
		self.assertEqual([p["key"] for p in plan], ["standard", "zero", "exempt"])
		self.assertEqual([p["rate"] for p in plan], [5.0, 0.0, 0.0])

	def test_titles_carry_the_rate(self):
		self.assertEqual(R.template_plan(5)[0]["title"], "VAT 5%")
		self.assertEqual(R.template_plan(15)[0]["title"], "VAT 15%")
		self.assertEqual(R.template_plan(7.5)[0]["title"], "VAT 7.5%")

	def test_titles_are_unique(self):
		titles = [p["title"] for p in R.template_plan(5)] + [p["title"] for p in R.purchase_plan(5)]
		self.assertEqual(len(titles), len(set(titles)))

	def test_purchase_plan(self):
		p = R.purchase_plan(10)
		self.assertEqual((len(p), p[0]["rate"], p[0]["title"]), (1, 10.0, "Input VAT 10%"))


class TestRate(unittest.TestCase):
	def test_valid(self):
		for r in (0, 5, "15", 100):
			self.assertIsNone(R.rate_problem(r), r)

	def test_invalid(self):
		for r in (-1, 101, "x", None):
			self.assertIsNotNone(R.rate_problem(r), r)
