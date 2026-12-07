import unittest

from thinknxg_aluworks.quotation import vat as V

VAT5 = [{"charge_type": "On Net Total", "rate": 5, "description": "VAT 5%"}]
LINES = [{"amount": 200.0, "quantity": 2}, {"amount": 45.0, "quantity": 1}]


class TestVat(unittest.TestCase):
	def test_single_vat_row_on_net_total(self):
		rows, total = V.compute_taxes(VAT5, 245.0)
		self.assertEqual(total, 12.25)
		self.assertEqual(rows[0]["total"], 257.25)

	def test_previous_row_charge_types(self):
		rows = [{"charge_type": "On Net Total", "rate": 10}, {"charge_type": "On Previous Row Amount", "rate": 10, "row_id": 1},
				{"charge_type": "On Previous Row Total", "rate": 5, "row_id": 2}]
		out, total = V.compute_taxes(rows, 100.0)
		self.assertEqual([t["amount"] for t in out], [10.0, 1.0, 5.55])
		self.assertEqual(total, 16.55)

	def test_actual_and_item_quantity(self):
		out, total = V.compute_taxes([{"charge_type": "Actual", "tax_amount": 7.5}, {"charge_type": "On Item Quantity", "rate": 2}], 100.0, 3)
		self.assertEqual([t["amount"] for t in out], [7.5, 6.0])
		self.assertEqual(total, 13.5)

	def test_template_errors(self):
		self.assertEqual(V.template_errors(VAT5), [])
		self.assertTrue(V.template_errors([{"charge_type": "On Net Total", "rate": 5, "included_in_print_rate": 1}]))
		self.assertTrue(V.template_errors([{"charge_type": "On Previous Row Total", "rate": 5, "row_id": 1}]))
		self.assertTrue(V.template_errors([{"charge_type": "Weird", "rate": 5}]))

	def test_share_adds_up_exactly(self):
		parts = V.share_over_lines(10.0, [1, 1, 1])
		self.assertEqual(round(sum(parts), 3), 10.0)
		self.assertEqual(V.share_over_lines(5.0, [0, 0]), [5.0, 0.0])
		self.assertEqual(V.share_over_lines(0, [0, 0]), [0.0, 0.0])
		self.assertEqual(V.share_over_lines(5.0, []), [])

	def test_quotation_lines_add_up_to_the_totals(self):
		extras, rows, s = V.vat_quotation(LINES, {"total_after_discount": 245.0}, VAT5)
		self.assertEqual(s["tax_total"], 12.25)
		self.assertEqual(s["grand_total"], 257.25)
		self.assertEqual([e["vat_amount"] for e in extras], [10.0, 2.25])
		self.assertEqual([e["amount_with_vat"] for e in extras], [210.0, 47.25])
		self.assertEqual([e["rate_with_vat"] for e in extras], [105.0, 47.25])
		self.assertEqual(round(sum(e["amount_with_vat"] for e in extras), 3), s["grand_total"])

	def test_overall_discount_is_shared_before_vat(self):
		extras, _, s = V.vat_quotation(LINES, {"total_after_discount": 220.5}, VAT5)
		self.assertEqual(s["tax_total"], 11.025)
		self.assertEqual(round(sum(e["amount_after_discount"] for e in extras), 3), 220.5)
		self.assertEqual(round(sum(e["vat_amount"] for e in extras), 3), 11.025)
		self.assertEqual(round(sum(e["amount_with_vat"] for e in extras), 3), 231.525)

	def test_no_template_means_no_vat(self):
		extras, rows, s = V.vat_quotation(LINES, {"total_after_discount": 245.0}, [])
		self.assertEqual(s, {"tax_total": 0.0, "grand_total": 245.0})
		self.assertEqual(rows, [])
		self.assertEqual([e["vat_amount"] for e in extras], [0.0, 0.0])

	def test_odd_amounts_still_reconcile(self):
		lines = [{"amount": 33.333, "quantity": 3}, {"amount": 33.333, "quantity": 1}, {"amount": 33.334, "quantity": 7}]
		extras, _, s = V.vat_quotation(lines, {"total_after_discount": 100.0}, VAT5)
		self.assertEqual(round(sum(e["vat_amount"] for e in extras), 3), s["tax_total"])
		self.assertEqual(round(sum(e["amount_with_vat"] for e in extras), 3), s["grand_total"])

	def test_matches_tolerance(self):
		self.assertTrue(V.vat_matches(12.25, 12.255))
		self.assertFalse(V.vat_matches(12.25, 12.5))
