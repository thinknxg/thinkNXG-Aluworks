import unittest

from thinknxg_aluworks.utils import formula as F


class TestFormula(unittest.TestCase):
	V = {"W": 1800, "H": 1200, "n": 2}

	def test_arithmetic(self):
		self.assertEqual(F.evaluate("W - 2 * 50", self.V), 1700)
		self.assertEqual(F.evaluate("(W + H) / 2", self.V), 1500)
		self.assertEqual(F.evaluate("W // 700", self.V), 2)
		self.assertEqual(F.evaluate("-n + 5", self.V), 3)
		self.assertEqual(F.evaluate("2 ** 3", {}), 8)

	def test_functions_and_conditions(self):
		self.assertEqual(F.evaluate("max(W, H)", self.V), 1800)
		self.assertEqual(F.evaluate("ceil(W / 700)", self.V), 3)
		self.assertEqual(F.evaluate("round(W / 7, 1)", self.V), 257.1)
		self.assertEqual(F.evaluate("2 if W > 1500 else 1", self.V), 2)
		self.assertTrue(F.evaluate_condition("W > 1000 and H < 2000", self.V))
		self.assertFalse(F.evaluate_condition("not (W > 1000)", self.V))
		self.assertTrue(F.evaluate_condition("", self.V))
		self.assertTrue(F.evaluate_condition(None, self.V))

	def test_rejects_unsafe_constructs(self):
		for bad in (
			"__import__('os').system('x')", "W.real", "[1,2][0]", "'a' + 'b'", "lambda: 1", "open('f')",
			"W if (yield) else 1", "exec('1')", "(1).__class__", "{1: 2}", "W[0]", "max(key=1)", "f(1)",
		):
			with self.assertRaises(F.FormulaError, msg=bad):
				F.evaluate(bad, self.V)

	def test_errors(self):
		with self.assertRaises(F.FormulaError):
			F.evaluate("W / 0", self.V)
		with self.assertRaises(F.FormulaError):
			F.evaluate("missing + 1", self.V)
		with self.assertRaises(F.FormulaError):
			F.evaluate("9 ** 99", {})
		with self.assertRaises(F.FormulaError):
			F.evaluate("", {})
		with self.assertRaises(F.FormulaError):
			F.evaluate("1 +", {})
		with self.assertRaises(F.FormulaError):
			F.evaluate("1" + " + 1" * 200, {})
		with self.assertRaises(F.FormulaError):
			F.evaluate("sqrt(-1)", {})

	def test_validate_and_names(self):
		self.assertEqual(F.names_used("max(W, H) + k"), {"W", "H", "k"})
		self.assertEqual(F.validate("W + 1", ["W"]), [])
		self.assertEqual(F.validate("W + z", ["W"]), ["Unknown variable z"])
		self.assertTrue(F.validate("W +", ["W"]))


if __name__ == "__main__":
	unittest.main()
