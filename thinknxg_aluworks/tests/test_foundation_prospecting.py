import frappe
from frappe.tests import IntegrationTestCase

from thinknxg_aluworks.prospecting import service


class TestProspecting(IntegrationTestCase):
	def setUp(self):
		self.company = frappe.defaults.get_defaults().company
		frappe.db.set_single_value("NXG Aluworks Settings", "auto_create_prospects", 1)
		frappe.db.set_single_value("CRM Settings", "allow_lead_duplication_based_on_emails", 0)

	def _enquiry(self, **kw):
		values = {
			"doctype": "NXG Enquiry", "company": self.company, "customer_name": "_Test Prospecting Co", "contact_person": "Said",
			"mobile_no": "+96890000031", "project_name": "_Test Tower", "project_type": "Residential", "material_type": "Aluminium",
		}
		values.update(kw)
		return frappe.get_doc(values).insert()

	def test_new_enquiry_gets_its_own_lead_and_a_prospect(self):
		enq = self._enquiry()
		self.assertTrue(enq.lead)
		self.assertTrue(enq.prospect)
		self.assertEqual(frappe.db.get_value("Lead", enq.lead, "company_name"), "_Test Prospecting Co")
		self.assertEqual(frappe.db.get_value("Prospect Lead", {"lead": enq.lead}, "parent"), enq.prospect)
		self.assertEqual(enq.prospect, "_Test Prospecting Co")

	def test_second_enquiry_of_the_same_company_has_a_new_lead_in_the_same_prospect(self):
		first = self._enquiry()
		second = self._enquiry(customer_name="_test  prospecting co", project_name="_Test Villa", mobile_no="+96890000032")
		self.assertNotEqual(first.lead, second.lead)
		self.assertEqual(first.prospect, second.prospect)
		leads = frappe.get_all("Prospect Lead", filters={"parent": first.prospect}, pluck="lead")
		self.assertIn(first.lead, leads)
		self.assertIn(second.lead, leads)
		self.assertEqual(len(set(leads)), len(leads))

	def test_enquiry_for_an_existing_customer_still_gets_a_lead_and_prospect(self):
		group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value("Customer Group", {"is_group": 0})
		territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value("Territory", {"is_group": 0})
		customer = frappe.get_doc({"doctype": "Customer", "customer_name": "_Test Existing Client", "customer_group": group, "territory": territory}).insert()
		enq = self._enquiry(customer=customer.name, customer_name=None)
		self.assertTrue(enq.lead)
		self.assertEqual(enq.customer, customer.name)
		self.assertEqual(enq.prospect, "_Test Existing Client")

	def test_a_customer_keeps_its_own_prospect(self):
		group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value("Customer Group", {"is_group": 0})
		territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value("Territory", {"is_group": 0})
		prospect = frappe.get_doc({"doctype": "Prospect", "company_name": "_Test Holding Group", "company": self.company}).insert()
		customer = frappe.get_doc({"doctype": "Customer", "customer_name": "_Test Subsidiary", "customer_group": group, "territory": territory, "prospect_name": prospect.name}).insert()
		enq = self._enquiry(customer=customer.name, customer_name=None)
		self.assertEqual(enq.prospect, prospect.name)

	def test_any_lead_saved_is_recorded_in_a_prospect(self):
		lead = frappe.get_doc({"doctype": "Lead", "first_name": "Aisha", "company_name": "_Test Walk In Co"}).insert()
		self.assertEqual(service.prospect_of_lead(lead.name), "_Test Walk In Co")
		lead.reload().save()
		self.assertEqual(frappe.db.count("Prospect Lead", {"lead": lead.name}), 1)

	def test_lead_without_a_company_gets_a_prospect_named_after_the_contact(self):
		lead = frappe.get_doc({"doctype": "Lead", "first_name": "Khalid", "last_name": "Zadjali"}).insert()
		self.assertTrue(service.prospect_of_lead(lead.name))

	def test_duplicate_email_does_not_block_the_enquiry(self):
		frappe.get_doc({"doctype": "Lead", "first_name": "Earlier", "email_id": "dup31@test.om"}).insert()
		enq = self._enquiry(email_id="dup31@test.om")
		self.assertTrue(enq.lead)
		self.assertFalse(frappe.db.get_value("Lead", enq.lead, "email_id"))
		self.assertEqual(enq.email_id, "dup31@test.om")

	def test_a_lead_cannot_be_shared_by_two_enquiries(self):
		first = self._enquiry()
		self.assertRaises(frappe.ValidationError, self._enquiry, lead=first.lead, project_name="_Test Other")

	def test_an_enquiry_saved_before_this_patch_gets_a_lead_when_saved_again(self):
		enq = self._enquiry()
		frappe.db.set_value("NXG Enquiry", enq.name, {"lead": None, "prospect": None})
		enq.reload()
		enq.remarks = "touched"
		enq.save()
		self.assertTrue(enq.lead)
		self.assertTrue(enq.prospect)

	def test_switching_the_automation_off(self):
		frappe.db.set_single_value("NXG Aluworks Settings", "auto_create_prospects", 0)
		enq = self._enquiry(customer_name="_Test Manual Co")
		self.assertFalse(enq.lead)
		self.assertFalse(enq.prospect)

	def test_converting_a_prospect_is_done_once_and_links_back(self):
		enq = self._enquiry(customer_name="_Test Converting Co")
		customer = service.convert_prospect(enq.prospect, enq.lead)
		self.assertEqual(service.convert_prospect(enq.prospect, enq.lead), customer)
		self.assertEqual(frappe.db.get_value("Customer", customer, "prospect_name"), enq.prospect)
		self.assertEqual(frappe.db.get_value("Customer", customer, "lead_name"), enq.lead)

	def test_create_customer_button_uses_the_prospect(self):
		from thinknxg_aluworks.api.enquiry import make_customer

		enq = self._enquiry(customer_name="_Test Button Co")
		customer = make_customer(enq.name)
		self.assertEqual(frappe.db.get_value("Customer", customer, "prospect_name"), enq.prospect)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", enq.name, "customer"), customer)

	def test_converting_refuses_a_name_clash_with_an_unlinked_customer(self):
		group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value("Customer Group", {"is_group": 0})
		territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value("Territory", {"is_group": 0})
		enq = self._enquiry(customer_name="_Test Clash Co")
		frappe.get_doc({"doctype": "Customer", "customer_name": "_Test Clash Co", "customer_group": group, "territory": territory}).insert()
		self.assertRaises(frappe.ValidationError, service.convert_prospect, enq.prospect, enq.lead)
