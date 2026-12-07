import unittest

from thinknxg_aluworks.setup import roles


class TestRoleSpec(unittest.TestCase):
	def test_exactly_the_eighteen_requested_roles(self):
		self.assertEqual(len(roles.ROLES), 18)
		self.assertEqual(len(set(roles.ROLES)), 18)
		self.assertIn("thinkNXG Administrator", roles.ROLES)
		self.assertIn("Management User", roles.ROLES)

	def test_permission_role_sets_are_known_roles(self):
		known = set(roles.ROLES) | {"System Manager"}
		for group in (roles.COST_READ_ROLES, roles.COST_WRITE_ROLES, roles.MASTER_WRITE_ROLES):
			self.assertTrue(set(group) <= known)

	def test_cost_writers_can_also_read(self):
		self.assertTrue(set(roles.COST_WRITE_ROLES) <= set(roles.COST_READ_ROLES))

	def test_cost_writers_hold_level0_write(self):
		# Frappe needs document-level (permlevel 0) write before a permlevel-1 field can be saved.
		self.assertTrue(set(roles.COST_WRITE_ROLES) <= set(roles.MASTER_WRITE_ROLES))


if __name__ == "__main__":
	unittest.main()
