# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGProjectRevision(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()


	def _project(self):
		company = frappe.db.get_value("Company", {}, "name")
		return frappe.get_doc({"doctype": "Project", "project_name": "Revision test " + frappe.generate_hash(length=6), "company": company}).insert(ignore_permissions=True)

	def _revision(self, project, reason="Client added a balcony door"):
		return frappe.get_doc({"doctype": "NXG Project Revision", "project": project.name, "reason": reason, "revision_type": "Scope Addition"}).insert(ignore_permissions=True)

	def _as(self, roles):
		from thinknxg_aluworks.tests.wf_support import act_as

		act_as(self, *roles)

	def _do(self, doc, action, **values):
		from thinknxg_aluworks.workflows.service import apply

		apply(doc.doctype, doc.name, action, **values)
		doc.reload()
		return doc.status

	def _approve(self, rev):
		self._as(["Management User"])
		self._do(rev, "Send for Approval")
		self._do(rev, "Approve")
		frappe.set_user("Administrator")
		return rev

	def test_first_revision_is_numbered_one_and_takes_project_data(self):
		project = self._project()
		rev = self._revision(project)
		self.assertEqual((rev.revision_no, rev.status, rev.company), (1, "Draft", project.company))
		self.assertIsNone(rev.previous_revision)
		self.assertEqual(rev.title, f"{project.name} Rev 1")

	def test_second_revision_links_to_the_first_and_only_one_is_open(self):
		project = self._project()
		first = self._revision(project)
		with self.assertRaises(frappe.ValidationError):
			self._revision(project)  # the first is still a draft
		self._approve(first)
		second = self._revision(project)
		self.assertEqual((second.revision_no, second.previous_revision), (2, first.name))

	def test_approval_marks_the_current_revision_and_keeps_history(self):
		project = self._project()
		first = self._approve(self._revision(project))
		self.assertEqual(first.is_current, 1)
		second = self._approve(self._revision(project))
		first.reload()
		self.assertEqual((first.is_current, second.is_current, first.status), (0, 1, "Approved"))
		self._do(second, "Cancel")
		first.reload()
		self.assertEqual((first.is_current, second.status), (1, "Cancelled"))

	def test_rejection_needs_a_reason_and_can_be_reopened(self):
		project = self._project()
		rev = self._revision(project)
		self._as(["Management User"])
		self._do(rev, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Reject", rejection_reason="  ")
		self._do(rev, "Reject", rejection_reason="Not agreed with the client")
		self.assertEqual((rev.status, rev.rejection_reason), ("Rejected", "Not agreed with the client"))
		self._do(rev, "Reopen")
		self.assertEqual(rev.status, "Draft")

	def test_only_management_approves(self):
		rev = self._revision(self._project())
		self._as(["Project Manager"])
		self._do(rev, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Approve")

	def test_an_approved_revision_cannot_be_edited(self):
		rev = self._approve(self._revision(self._project()))
		rev.reason = "Something else"
		with self.assertRaises(frappe.ValidationError):
			rev.save()

	def test_numbers_are_not_reused_after_cancellation(self):
		project = self._project()
		first = self._revision(project)
		self._as(["Management User"])
		self._do(first, "Cancel")
		second = self._revision(project)
		self.assertEqual(second.revision_no, 2)

	def test_a_revision_with_a_budget_cannot_be_cancelled_or_deleted(self):
		project = self._project()
		rev = self._approve(self._revision(project))
		from unittest import mock

		with mock.patch("thinknxg_aluworks.revision.service.records_of", return_value=[("NXG Project Budget", 1)]):
			with self.assertRaises(frappe.ValidationError):
				self._do(rev, "Cancel")
			with self.assertRaises(frappe.ValidationError):
				rev.delete()

	def test_the_dimension_exists_on_the_ledger(self):
		self.assertTrue(frappe.db.has_column("GL Entry", "project_revision"))
		self.assertTrue(frappe.get_meta("Purchase Order").has_field("project_revision"))

	def test_transactions_may_only_use_an_approved_revision_of_their_own_project(self):
		from thinknxg_aluworks.revision.service import apply_project_revision

		project, other = self._project(), self._project()
		draft = self._revision(project)
		po = frappe.new_doc("Purchase Order")
		po.project = project.name
		po.project_revision = draft.name
		with self.assertRaises(frappe.ValidationError):
			apply_project_revision(po)  # not approved yet
		self._approve(draft)
		apply_project_revision(po)
		po.project = other.name
		with self.assertRaises(frappe.ValidationError):
			apply_project_revision(po)  # revision of another project

	def test_a_header_revision_fills_blank_lines(self):
		from thinknxg_aluworks.revision.service import apply_project_revision

		project = self._project()
		rev = self._approve(self._revision(project))
		po = frappe.new_doc("Purchase Order")
		po.project = project.name
		po.project_revision = rev.name
		po.append("items", {"item_code": "x"})
		apply_project_revision(po)
		self.assertEqual(po.items[0].project_revision, rev.name)

	def test_a_journal_entry_posts_the_revision_to_the_ledger(self):
		project = self._project()
		rev = self._approve(self._revision(project))
		company = project.company
		accounts = frappe.get_all("Account", filters={"company": company, "is_group": 0, "root_type": ["in", ["Expense", "Asset"]], "account_type": ["in", ["", None, "Cost of Goods Sold", "Expense Account"]]}, fields=["name", "root_type"], limit=40)
		expense = next((a.name for a in accounts if a.root_type == "Expense"), None)
		asset = next((a.name for a in accounts if a.root_type == "Asset"), None)
		if not (expense and asset):
			self.skipTest("the test company has no expense and asset account")
		cost_center = frappe.db.get_value("Company", company, "cost_center")
		je = frappe.get_doc({"doctype": "Journal Entry", "company": company, "posting_date": frappe.utils.today(), "accounts": [
			{"account": expense, "debit_in_account_currency": 100, "project": project.name, "project_revision": rev.name, "cost_center": cost_center},
			{"account": asset, "credit_in_account_currency": 100, "cost_center": cost_center}]})
		je.insert(ignore_permissions=True)
		je.submit()
		rows = frappe.get_all("GL Entry", filters={"voucher_no": je.name, "account": expense}, fields=["project", "project_revision"])
		self.assertEqual((rows[0].project, rows[0].project_revision), (project.name, rev.name))
		with self.assertRaises(frappe.ValidationError):
			self._do(rev, "Cancel")  # the ledger now carries it
