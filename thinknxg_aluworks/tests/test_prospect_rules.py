import unittest

from thinknxg_aluworks.prospecting import rules as R


class TestProspectRules(unittest.TestCase):
	def test_key_is_the_cleaned_company_name(self):
		self.assertEqual(R.prospect_key("  Al   Noor  Contracting "), "Al Noor Contracting")
		self.assertEqual(R.prospect_key("", "Said Ali"), "Said Ali")
		self.assertEqual(R.prospect_key(None, None), "")

	def test_key_is_capped_at_the_name_limit(self):
		self.assertEqual(len(R.prospect_key("x" * 300)), 140)

	def test_same_key_ignores_case_and_spacing(self):
		self.assertTrue(R.same_key("Al Noor  Co", "al noor co"))
		self.assertFalse(R.same_key("Al Noor", "Al Nour"))

	def test_lead_values_from_an_enquiry(self):
		v = R.lead_values({"company": "C", "contact_person": " Said ", "mobile_no": "+968 9", "email_id": "s@x.om",
						   "enquiry_source": "Website", "sales_representative": "a@x.om"}, "Al Noor Co")
		self.assertEqual(v["first_name"], "Said")
		self.assertEqual(v["company_name"], "Al Noor Co")
		self.assertEqual(v["utm_source"], "Website")
		self.assertEqual(v["lead_owner"], "a@x.om")
		self.assertEqual(v["request_type"], "Product Enquiry")

	def test_lead_values_fall_back_to_the_company_for_the_contact(self):
		v = R.lead_values({"company": "C"}, "Al Noor Co")
		self.assertEqual(v["first_name"], "Al Noor Co")
		self.assertNotIn("mobile_no", v)
		self.assertNotIn("email_id", v)

	def test_duplicate_email_is_dropped_not_fatal(self):
		values = {"first_name": "A", "email_id": "a@x.om"}
		kept, dropped = R.drop_duplicate_email(values, True, False)
		self.assertNotIn("email_id", kept)
		self.assertEqual(dropped, "a@x.om")
		self.assertEqual(R.drop_duplicate_email(values, True, True), (values, None))
		self.assertEqual(R.drop_duplicate_email(values, False, False), (values, None))

	def test_prospect_values(self):
		v = R.prospect_values("Al Noor Co", {"company": "C", "territory": "Oman", "lead_owner": "a@x.om", "lead_name": "Said"})
		self.assertEqual(v, {"company_name": "Al Noor Co", "company": "C", "territory": "Oman", "prospect_owner": "a@x.om"})
