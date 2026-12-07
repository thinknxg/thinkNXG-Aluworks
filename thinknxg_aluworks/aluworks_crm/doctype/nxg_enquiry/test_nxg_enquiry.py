# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGEnquiry(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _make(self, **kw):
		values = {
			"doctype": "NXG Enquiry", "company": frappe.defaults.get_defaults().company, "customer_name": "_Test Customer",
			"mobile_no": "+96890000001", "project_name": "_Test Villa", "project_type": "Residential", "material_type": "Aluminium",
		}
		values.update(kw)
		return frappe.get_doc(values)

	def test_naming_and_defaults(self):
		doc = self._make().insert()
		self.assertTrue(doc.name.startswith("ENQ-"))
		self.assertEqual(doc.status, "Open")

	def test_contact_required(self):
		self.assertRaises(frappe.ValidationError, self._make(mobile_no="").insert)

	def test_lost_needs_reason_and_won_is_final(self):
		doc = self._make().insert()
		doc.status = "Lost"
		self.assertRaises(frappe.ValidationError, doc.save)
		doc.reload()
		doc.status = "Won"
		doc.save()
		doc.status = "Open"
		self.assertRaises(frappe.ValidationError, doc.save)

	def test_follow_up_summary_and_assignment(self):
		doc = self._make(sales_representative="Administrator").insert()
		doc.append("follow_ups", {"follow_up_date": "2026-12-01", "mode": "Call", "notes": "Called", "next_follow_up_date": "2026-12-09"})
		doc.save()
		self.assertEqual(str(doc.next_follow_up_date), "2026-12-09")
		self.assertEqual(str(doc.last_contacted_on), "2026-12-01")
		self.assertTrue(frappe.db.exists("ToDo", {"reference_type": "NXG Enquiry", "reference_name": doc.name, "status": "Open"}))

	def test_reminder_job_is_idempotent(self):
		from thinknxg_aluworks.aluworks_crm.reminders import send_followup_reminders

		doc = self._make(sales_representative="Administrator", next_follow_up_date="2026-01-01").insert()
		send_followup_reminders()
		count = frappe.db.count("ToDo", {"reference_name": doc.name, "date": "2026-01-01"})
		send_followup_reminders()
		self.assertEqual(frappe.db.count("ToDo", {"reference_name": doc.name, "date": "2026-01-01"}), count)

	def test_make_site_survey_mapping(self):
		from thinknxg_aluworks.api.enquiry import make_site_survey

		doc = self._make().insert()
		survey = make_site_survey(doc.name)
		self.assertEqual(survey.enquiry, doc.name)
