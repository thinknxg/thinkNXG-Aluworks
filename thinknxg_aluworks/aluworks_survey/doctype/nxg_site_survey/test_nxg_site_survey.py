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

	def test_opening_series_numbers_the_openings_and_carries_to_project_openings(self):
		enq = self._enquiry()
		rows = [self._row(opening_series="MW01", opening_ref=None, room="A"), self._row(opening_series="MW01", opening_ref=None, room="B"),
				self._row(opening_series="MW01", opening_ref=None, room="C", product_category="Door", height=2100)]
		doc = self._survey(enq.name, rows).insert()
		self.assertEqual([r.opening_ref for r in doc.measurements], ["MW01-W-01", "MW01-W-02", "MW01-D-01"])
		doc.save()  # saving again does not renumber
		self.assertEqual([r.opening_ref for r in doc.measurements], ["MW01-W-01", "MW01-W-02", "MW01-D-01"])
		doc.submit()
		openings = frappe.get_all("NXG Project Opening", {"enquiry": enq.name}, ["name", "opening_ref", "opening_series", "source_survey", "source_row"], order_by="opening_ref")
		self.assertEqual([o.opening_ref for o in openings], ["MW01-D-01", "MW01-W-01", "MW01-W-02"])
		self.assertEqual({o.opening_series for o in openings}, {"MW01"})
		self.assertEqual({o.source_row for o in openings}, {r.name for r in doc.measurements})
		self.assertEqual({o.source_survey for o in openings}, {doc.name})
		opening = frappe.get_doc("NXG Project Opening", openings[0].name)
		opening.opening_ref = "OTHER-1"
		self.assertRaises(frappe.ValidationError, opening.save)

	def test_amended_survey_keeps_the_numbers_and_a_second_survey_continues(self):
		enq = self._enquiry()
		original = self._survey(enq.name, [self._row(opening_series="MW01", opening_ref=None)]).insert()
		original.submit()
		original.cancel()
		original.reload()
		revised = frappe.copy_doc(original)
		revised.docstatus = 0
		revised.amended_from = original.name
		revised.insert()
		self.assertEqual(revised.measurements[0].opening_ref, "MW01-W-01")
		revised.submit()
		self.assertEqual(frappe.get_all("NXG Project Opening", {"enquiry": enq.name, "status": "Active"}, pluck="opening_ref"), ["MW01-W-01"])
		second = self._survey(enq.name, [self._row(opening_series="MW01", opening_ref=None, room="Other")]).insert()
		self.assertEqual(second.measurements[0].opening_ref, "MW01-W-02")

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

	def test_revise_cancels_and_opens_an_amended_draft_and_openings_are_locked(self):
		from thinknxg_aluworks.api.survey import revise_survey

		enq = self._enquiry()
		first = self._survey(enq.name, [self._row()]).insert()
		first.submit()
		opening = frappe.get_doc("NXG Project Opening", {"enquiry": enq.name})
		opening.width_mm = 1300
		self.assertRaises(frappe.ValidationError, opening.save)
		name = revise_survey(first.name)
		first.reload()
		revised = frappe.get_doc("NXG Site Survey", name)
		self.assertEqual((first.docstatus, revised.docstatus, revised.amended_from), (2, 0, first.name))
		revised.measurements[0].width = 1250
		revised.save()
		revised.submit()
		self.assertEqual(frappe.db.get_value("NXG Project Opening", opening.name, ["status", "width_mm"]), ("Active", 1250))
		self.assertRaises(frappe.ValidationError, revise_survey, first.name)
