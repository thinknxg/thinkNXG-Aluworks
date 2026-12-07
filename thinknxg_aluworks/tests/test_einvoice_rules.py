import unittest

from thinknxg_aluworks.einvoice import rules as R


def invoice(**kw):
	base = {
		"invoice_no": "SINV-0001", "posting_date": "2026-12-01", "currency": "AED", "seller_name": "Seller LLC", "seller_tax_id": "100123456700003",
		"seller_address": "Dubai", "buyer_name": "Buyer LLC", "buyer_tax_id": "100999999900003", "buyer_address": "Sharjah", "buyer_is_business": True,
		"lines": [{"description": "Window W1", "qty": 2, "rate": 500, "net": 1000, "tax_rate": 5, "tax_amount": 50}],
		"net_total": 1000, "tax_total": 50, "grand_total": 1050,
	}
	base.update(kw)
	return base


class TestTaxIds(unittest.TestCase):
	def test_uae_needs_fifteen_digits(self):
		self.assertIsNone(R.tax_id_problem("UAE PINT AE", "100123456700003", "x"))
		self.assertIsNotNone(R.tax_id_problem("UAE PINT AE", "1001234567", "x"))
		self.assertIsNotNone(R.tax_id_problem("UAE PINT AE", "10012345670000A", "x"))

	def test_ksa_starts_and_ends_with_three(self):
		self.assertIsNone(R.tax_id_problem("KSA ZATCA", "300000000000003", "x"))
		self.assertIsNotNone(R.tax_id_problem("KSA ZATCA", "100000000000003", "x"))
		self.assertIsNotNone(R.tax_id_problem("KSA ZATCA", "300000000000001", "x"))
		self.assertIsNotNone(R.tax_id_problem("KSA ZATCA", "3000003", "x"))

	def test_other_schemes_only_need_a_value(self):
		self.assertIsNone(R.tax_id_problem("Oman Fawtara", "OM1100000000", "x"))
		self.assertIsNotNone(R.tax_id_problem("Oman Fawtara", "  ", "x"))
		self.assertIsNotNone(R.tax_id_problem("Bahrain", None, "x"))

	def test_digits(self):
		self.assertEqual(R.digits("OM-12 3"), "123")


class TestLineTax(unittest.TestCase):
	rows = [{"charge_type": "On Net Total", "account_head": "VAT", "rate": 5}]

	def test_rate_from_the_tax_row(self):
		self.assertEqual(R.line_tax_rate(self.rows), 5.0)

	def test_item_override(self):
		self.assertEqual(R.line_tax_rate(self.rows, {"VAT": 0}), 0.0)

	def test_other_charge_types_do_not_count(self):
		self.assertEqual(R.line_tax_rate(self.rows + [{"charge_type": "Actual", "account_head": "X", "rate": 9}]), 5.0)

	def test_no_tax_rows(self):
		self.assertEqual(R.line_tax_rate([]), 0.0)

	def test_unsupported_rows_are_named(self):
		rows = self.rows + [{"charge_type": "Actual", "description": "Freight"}, {"charge_type": "On Previous Row Total", "account_head": "Y"}]
		self.assertEqual(R.unsupported_taxes(rows), ["Freight", "Y"])


class TestSummary(unittest.TestCase):
	def test_grouped_by_rate(self):
		lines = [{"net": 100, "tax_rate": 5, "tax_amount": 5}, {"net": 50, "tax_rate": 5, "tax_amount": 2.5}, {"net": 30, "tax_rate": 0, "tax_amount": 0}]
		self.assertEqual(R.tax_summary(lines), [{"rate": 0.0, "taxable": 30.0, "tax": 0.0}, {"rate": 5.0, "taxable": 150.0, "tax": 7.5}])


class TestReadiness(unittest.TestCase):
	def test_a_complete_uae_invoice_is_ready(self):
		self.assertEqual(R.readiness("UAE PINT AE", invoice()), [])

	def test_no_scheme(self):
		self.assertTrue(any("no e-invoice scheme" in p for p in R.readiness(None, invoice())))
		self.assertTrue(any("no e-invoice scheme" in p for p in R.readiness("None", invoice())))

	def test_missing_basics(self):
		p = R.readiness("UAE PINT AE", invoice(invoice_no="", posting_date=None, currency=""))
		self.assertEqual(len(p), 3)

	def test_seller_trn(self):
		self.assertTrue(any("company's" in p for p in R.readiness("UAE PINT AE", invoice(seller_tax_id="123"))))

	def test_business_buyer_needs_a_trn_in_the_uae(self):
		self.assertTrue(any("customer's" in p for p in R.readiness("UAE PINT AE", invoice(buyer_tax_id=""))))

	def test_consumer_buyer_needs_no_trn(self):
		self.assertEqual(R.readiness("UAE PINT AE", invoice(buyer_tax_id="", buyer_is_business=False)), [])

	def test_oman_does_not_need_a_buyer_trn(self):
		self.assertEqual(R.readiness("Oman Fawtara", invoice(seller_tax_id="OM1100000000", buyer_tax_id="", seller_address="")), [])

	def test_ksa_business_buyer_needs_an_address(self):
		p = R.readiness("KSA ZATCA", invoice(seller_tax_id="300000000000003", buyer_tax_id="300000000000003", buyer_address=""))
		self.assertTrue(any("address" in x for x in p))

	def test_buyer_name(self):
		self.assertTrue(any("no name" in p for p in R.readiness("UAE PINT AE", invoice(buyer_name=""))))

	def test_lines(self):
		self.assertTrue(any("no lines" in p for p in R.readiness("UAE PINT AE", invoice(lines=[], net_total=0, tax_total=0, grand_total=0))))
		bad = invoice(lines=[{"description": "", "qty": 1, "rate": 1, "net": 1000, "tax_rate": None, "tax_amount": 50}])
		p = R.readiness("UAE PINT AE", bad)
		self.assertTrue(any("Line 1 has no description" in x for x in p))
		self.assertTrue(any("no VAT rate" in x for x in p))

	def test_totals_must_reconcile(self):
		self.assertTrue(any("net total" in p for p in R.readiness("UAE PINT AE", invoice(net_total=900, grand_total=950))))
		self.assertTrue(any("VAT on the lines" in p for p in R.readiness("UAE PINT AE", invoice(tax_total=60, grand_total=1060))))
		self.assertTrue(any("grand total" in p for p in R.readiness("UAE PINT AE", invoice(grand_total=2000))))

	def test_small_rounding_is_tolerated(self):
		self.assertEqual(R.readiness("UAE PINT AE", invoice(tax_total=50.03, grand_total=1050.03)), [])

	def test_unsupported_tax_rows_block(self):
		self.assertTrue(any("Freight" in p for p in R.readiness("UAE PINT AE", invoice(unsupported_taxes=["Freight"]))))


class TestPayload(unittest.TestCase):
	def test_structure(self):
		p = R.build_payload("UAE PINT AE", invoice())
		self.assertEqual(p["scheme"], "UAE PINT AE")
		self.assertEqual(p["invoice"]["type_code"], "380")
		self.assertEqual(p["seller"]["tax_id"], "100123456700003")
		self.assertEqual(p["lines"][0]["position"], 1)
		self.assertEqual(p["totals"], {"net": 1000.0, "tax": 50.0, "grand": 1050.0})
		self.assertEqual(p["tax_summary"], [{"rate": 5.0, "taxable": 1000.0, "tax": 50.0}])

	def test_credit_note_code(self):
		self.assertEqual(R.build_payload("UAE PINT AE", invoice(is_return=True))["invoice"]["type_code"], "381")

	def test_is_json_ready(self):
		import json

		json.dumps(R.build_payload("UAE PINT AE", invoice()), default=str)
