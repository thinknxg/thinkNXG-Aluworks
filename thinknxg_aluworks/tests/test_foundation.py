import frappe
from frappe.tests import IntegrationTestCase

from thinknxg_aluworks.setup.master_data import ITEM_GROUPS
from thinknxg_aluworks.setup.roles import ROLES


class TestFoundation(IntegrationTestCase):
	def test_roles_exist_with_desk_access(self):
		for role in ROLES:
			self.assertTrue(frappe.db.exists("Role", role), role)
		self.assertEqual(frappe.db.get_value("Role", "thinkNXG Administrator", "desk_access"), 1)

	def test_item_groups_and_uom(self):
		for group in ITEM_GROUPS:
			self.assertTrue(frappe.db.exists("Item Group", group), group)
		self.assertTrue(frappe.db.exists("UOM", "Bar"))

	def test_workspace_loaded(self):
		self.assertTrue(frappe.db.exists("Workspace", "thinkNXG Aluworks"))

	def test_doctypes_registered_in_module(self):
		for name in (
			"NXG Aluworks Settings", "NXG Colour Finish", "NXG Product System", "NXG Product Series",
			"NXG Profile Master", "NXG Hardware Master", "NXG Glass Specification",
		):
			self.assertTrue(frappe.db.exists("DocType", name), name)

	def test_api(self):
		from thinknxg_aluworks.api.system import convert_length, get_app_info

		self.assertEqual(convert_length(1, "in", "mm"), 25.4)
		self.assertRaises(frappe.ValidationError, convert_length, 1, "yard", "mm")
		self.assertEqual(get_app_info()["app"], "thinkNXG Aluworks")

	def test_sample_loader_is_idempotent(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		first = load_sample_masters()
		self.assertGreater(first, 0)
		self.assertEqual(load_sample_masters(), 0)
