import frappe
from frappe.tests import IntegrationTestCase


class TestDemoButton(IntegrationTestCase):
	def test_status_is_reported(self):
		from thinknxg_aluworks.api.demo import demo_status

		out = demo_status()
		self.assertIn(out["state"], ("idle", "running", "done", "failed"))

	def test_only_administrators_may_start_it(self):
		from thinknxg_aluworks.api.demo import load_demo_data

		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, load_demo_data)
		finally:
			frappe.set_user("Administrator")

	def test_refuses_without_the_demo_company(self):
		from thinknxg_aluworks.api.demo import load_demo_data

		if frappe.db.exists("Company", "Gulf Glass and Aluminium LLC"):
			self.skipTest("the demo company exists on this site")
		self.assertRaises(frappe.ValidationError, load_demo_data)

	def test_remove_refuses_when_there_is_nothing_to_remove(self):
		from thinknxg_aluworks.api.demo import remove_demo_data
		from thinknxg_aluworks.demo.loader import status

		if status()["loaded"]:
			self.skipTest("demo data present")
		self.assertRaises(frappe.ValidationError, remove_demo_data)

	def test_remove_is_for_administrators(self):
		from thinknxg_aluworks.api.demo import remove_demo_data

		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, remove_demo_data)
		finally:
			frappe.set_user("Administrator")

	def test_transaction_deletion_can_reach_snags_and_reservations(self):
		# ERPNext's Transaction Deletion Record only removes doctypes that have a Link field named "company".
		for doctype in ("NXG Snag", "NXG Stock Reservation"):
			field = frappe.get_meta(doctype).get_field("company")
			self.assertTrue(field and field.options == "Company", doctype)

	def test_enquiry_delete_with_linked_is_for_administrators(self):
		from thinknxg_aluworks.api.cleanup import delete_enquiry_with_linked

		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, delete_enquiry_with_linked, "x")
		finally:
			frappe.set_user("Administrator")

	def test_cascade_flag_is_off_after_a_refused_call(self):
		from thinknxg_aluworks.api.cleanup import delete_enquiry_with_linked

		self.assertRaises(frappe.ValidationError, delete_enquiry_with_linked, "ENQ-does-not-exist")
		self.assertFalse(frappe.flags.get("nxg_cascade_delete"))
