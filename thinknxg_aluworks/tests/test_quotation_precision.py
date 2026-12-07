import unittest

from thinknxg_aluworks.quotation import pricing, vat

ITEMS = [{"quantity": 2, "list_rate": 101.993, "discount_percent": 0, "unit_cost": 50}]


class TestCurrencyPrecision(unittest.TestCase):
	def test_default_is_three_decimals(self):
		_, totals = pricing.price_quotation(ITEMS, 0)
		self.assertEqual(totals["net_total"], 203.986)

	def test_two_decimals_for_aed_and_sar(self):
		with pricing.precision(2):
			lines, totals = pricing.price_quotation(ITEMS, 0)
		self.assertEqual(lines[0]["net_rate"], 101.99)
		self.assertEqual(totals["net_total"], 203.98)
		self.assertEqual(totals["total_list"], totals["net_total"])

	def test_no_discount_means_list_equals_net_at_any_precision(self):
		for digits in (2, 3):
			with pricing.precision(digits):
				_, totals = pricing.price_quotation(ITEMS, 0)
			self.assertEqual(totals["total_list"], totals["total_after_discount"])

	def test_the_setting_does_not_leak(self):
		with pricing.precision(2):
			pass
		self.assertEqual(pricing.r3(1.23456), 1.235)
		self.assertEqual(vat.r3(1.23456), 1.235)

	def test_vat_follows_the_same_precision(self):
		with pricing.precision(2):
			self.assertEqual(vat.r3(9.995), 9.99)
