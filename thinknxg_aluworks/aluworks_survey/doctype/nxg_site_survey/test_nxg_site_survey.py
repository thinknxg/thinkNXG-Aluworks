# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGSiteSurvey(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _enquiry(self):
		return frappe.get_doc(
			{
				"doctype": "NXG Enquiry", "company": frappe.defaults.get_defaults().company, "customer_name": "_Test Customer",
				"mobile_no": "+96890000002", "project_name": "_Test Tower", "project_type": "Commercial", "material_type": "Aluminium",
			}
		).insert()

	def _survey(self, enquiry, rows):
		doc = frappe.get_doc({"doctype": "NXG Site Survey", "enquiry": enquiry, "surveyor": "Administrator"})
		for row in rows:
			doc.append("measurements", row)
		return doc

	def _row(self, **kw):
		base = {"floor": "1", "room": "Living", "opening_ref": "W1", "product_category": "Window", "unit": "mm", "width": 1200, "height": 1500, "quantity": 2}
		base.update(kw)
		return base

	def test_derived_values_and_totals(self):
		doc = self._survey(self._enquiry().name, [self._row(unit="cm", width=120, height=150)]).insert()
		self.assertEqual(doc.measurements[0].width_mm, 1200)
		self.assertEqual(doc.total_openings, 2)
		self.assertEqual(doc.total_area_sqm, 3.6)

	def test_duplicate_opening_rejected(self):
		doc = self._survey(self._enquiry().name, [self._row(), self._row()])
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_submit_creates_openings_and_updates_enquiry(self):
		enq = self._enquiry()
		doc = self._survey(enq.name, [self._row(), self._row(opening_ref="D1", product_category="Door", height=2100)]).insert()
		doc.submit()
		openings = frappe.get_all("NXG Project Opening", {"enquiry": enq.name, "status": "Active"})
		self.assertEqual(len(openings), 2)
		self.assertEqual(frappe.db.get_value("NXG Enquiry", enq.name, "status"), "Survey Done")

	def test_amend_revises_opening_and_cancel_supersedes(self):
		enq = self._enquiry()
		first = self._survey(enq.name, [self._row()]).insert()
		first.submit()
		name = frappe.db.get_value("NXG Project Opening", {"enquiry": enq.name}, "name")
		first.cancel()
		first.reload()
		self.assertEqual(frappe.db.get_value("NXG Project Opening", name, "status"), "Superseded")
		amended = frappe.copy_doc(first)
		amended.docstatus = 0
		amended.amended_from = first.name
		amended.measurements[0].width = 1250
		amended.insert()
		amended.submit()
		opening = frappe.get_doc("NXG Project Opening", name)
		self.assertEqual((opening.status, opening.revision, opening.width_mm), ("Active", 2, 1250))
