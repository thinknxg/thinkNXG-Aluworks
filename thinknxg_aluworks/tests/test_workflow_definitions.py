import unittest

from thinknxg_aluworks.workflows import definitions as D


class TestDefinitions(unittest.TestCase):
	def test_every_definition_is_sound(self):
		for doctype in D.WORKFLOWS:
			self.assertEqual(D.problems(doctype), [], doctype)

	def test_every_workflow_starts_in_draft(self):
		for doctype, spec in D.WORKFLOWS.items():
			self.assertEqual(spec["states"][0][0], "Draft", doctype)

	def test_administrators_may_take_every_action(self):
		for doctype in D.WORKFLOWS:
			built = D.build(doctype)
			actions = {(t["state"], t["action"]) for t in built["transitions"]}
			for state, action in actions:
				self.assertTrue(set(D.ADMINS) <= set(D.roles_for(doctype, state, action)), (doctype, state, action))

	def test_boq_follows_the_review_then_approval_path(self):
		self.assertEqual(D.next_state("NXG Project BOQ", "Draft", "Send for Review"), "Pending Review")
		self.assertEqual(D.next_state("NXG Project BOQ", "Pending Review", "Send for Approval"), "Pending Approval")
		self.assertEqual(D.next_state("NXG Project BOQ", "Pending Approval", "Approve"), "Approved")
		self.assertIsNone(D.next_state("NXG Project BOQ", "Draft", "Approve"))
		self.assertIsNone(D.next_state("NXG Project BOQ", "Approved", "Reject"))
		self.assertEqual(D.next_state("NXG Project BOQ", "Approved", "Revise"), "Draft")
		self.assertIsNone(D.next_state("NXG Project BOQ", "Material Request Created", "Cancel"))

	def test_purchase_manager_approves_a_boq_only_under_the_limit(self):
		built = D.build("NXG Project BOQ")
		rows = [t for t in built["transitions"] if t["action"] == "Approve" and t["allowed"] == "Purchase Manager"]
		self.assertEqual(len(rows), 1)
		self.assertIn("boq_purchase_approval_limit", rows[0]["condition"])
		management = [t for t in built["transitions"] if t["action"] == "Approve" and t["allowed"] == "Management User"]
		self.assertEqual(management[0]["condition"], "")

	def test_reject_is_open_to_reviewers_not_to_the_preparer(self):
		self.assertNotIn("Design Engineer", D.roles_for("NXG Project BOQ", "Pending Approval", "Reject"))
		self.assertIn("Project Manager", D.roles_for("NXG Project BOQ", "Pending Review", "Reject"))

	def test_quotation_needs_approval_only_when_flagged(self):
		rows = [t for t in D.build("NXG Quotation")["transitions"] if t["action"] == "Request Approval"]
		self.assertTrue(all(t["condition"] == "doc.approval_required" for t in rows))

	def test_budget_revision_is_approved_by_management_only(self):
		self.assertEqual(sorted(set(D.roles_for("NXG Budget Revision Request", "Pending Approval", "Approve")) - set(D.ADMINS)), ["Management User"])

	def test_state_editors_include_the_roles_that_act_from_it(self):
		built = D.build("NXG Project BOQ")
		row = [s for s in built["states"] if s["state"] == "Pending Approval"][0]
		self.assertIn("Management User", row["allow_edit"])

	def test_digest_ignores_row_order_and_changes_with_content(self):
		built = D.build("NXG Estimate")
		shuffled = dict(built, transitions=list(reversed(built["transitions"])))
		self.assertEqual(D.digest(built), D.digest(shuffled))
		changed = dict(built, transitions=built["transitions"][1:])
		self.assertNotEqual(D.digest(built), D.digest(changed))
