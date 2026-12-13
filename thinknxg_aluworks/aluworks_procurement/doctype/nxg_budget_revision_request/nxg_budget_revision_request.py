# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt

from thinknxg_aluworks.budget import revision_rules as rules
from thinknxg_aluworks.budget import revision_service as service
from thinknxg_aluworks.revision import rules as project_revision_rules


class NXGBudgetRevisionRequest(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		budget: DF.Link
		project: DF.Link | None
		project_revision: DF.Link | None
		boq_revision_request: DF.Link | None
		status: Literal["Draft", "Pending Approval", "Applied", "Rejected", "Cancelled"] | None
		revision_no: DF.Int
		reason_category: Literal["Client Variation", "Design Change", "Scope Addition", "Scope Omission", "Price Escalation", "Reallocation", "Contingency Release", "Other"]
		company: DF.Link | None
		currency: DF.Link | None
		reason: DF.SmallText
		lines: DF.Table[NXGBudgetRevisionLine]
		revision_type: Literal["No Change", "Increase", "Decrease", "Reallocation"] | None
		current_total: DF.Currency
		revised_total: DF.Currency
		net_change: DF.Currency
		net_change_percent: DF.Percent
		total_increase: DF.Currency
		total_decrease: DF.Currency
		prepared_by: DF.Link | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		rejection_reason: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		budget = self.check_budget()
		if self.is_new():
			service.lock_budget(self.budget)
			self.status = "Draft"
			self.prepared_by = frappe.session.user
			if not self.lines:
				service.load_lines(self, budget)
		other = service.open_requests(self.budget, exclude=self.name)
		if self.status in rules.OPEN and other:
			frappe.throw(_("{0} is still open for this budget. Apply, reject or cancel it first.").format(", ".join(other)))
		if self.status != "Applied":
			self.revision_no = flt(budget.revision_no) + 1
		self.title = f"{self.budget} Rev {self.revision_no}"
		self.check_project_revision(budget)
		self.check_locked()
		if not (self.reason or "").strip():
			frappe.throw(_("Give the reason for the revision"))
		if self.status in rules.EDITABLE:
			service.refresh_current(self, budget)
			service.evaluate(self, budget)

	def check_budget(self):
		budget = frappe.get_doc("NXG Project Budget", self.budget)
		if self.status in rules.OPEN and budget.status != "Approved":
			frappe.throw(_("Budget {0} is {1}. Only an approved budget can be revised.").format(budget.name, budget.status.lower()))
		self.project, self.company, self.currency = budget.project, budget.company, budget.currency
		return budget

	def check_project_revision(self, budget):
		if not self.project_revision:
			return
		rev = frappe.db.get_value("NXG Project Revision", self.project_revision, ["project", "status"], as_dict=True)
		if not rev:
			frappe.throw(_("Project Revision {0} does not exist").format(self.project_revision))
		problem = project_revision_rules.posting_problem(rev.status, "NXG Project Budget", rev.project, budget.project)
		if problem == "project":
			frappe.throw(_("Project Revision {0} belongs to project {1}, not {2}").format(self.project_revision, rev.project, budget.project))
		if problem == "status" and self.status in rules.OPEN:
			frappe.throw(_("Project Revision {0} is {1}. It must be approved before budget changes are booked to it.").format(self.project_revision, rev.status.lower()))

	def check_locked(self):
		if self.is_new() or self.flags.system_update:
			return
		old = self.get_doc_before_save()
		if not old or old.status in rules.EDITABLE:
			return
		sig = lambda d: (d.reason, d.reason_category, d.project_revision, [(r.budget_line, r.budget_head, r.description, flt(r.revised_amount)) for r in d.lines])
		if sig(old) != sig(self):
			frappe.throw(_("This revision is {0}. It cannot be edited.").format(old.status.lower()))

	def on_trash(self):
		if self.status == "Applied":
			frappe.throw(_("An applied revision is part of the budget history and cannot be deleted"))

	def _go(self, action, **kw):
		service.check_role(action)
		target = rules.next_status(self.status, action)
		if not target:
			frappe.throw(_("A {0} revision cannot do this").format(self.status.lower()))
		self.status = target
		for k, v in kw.items():
			self.set(k, v)
		self.flags.system_update = True
		try:
			self.save()
		finally:
			self.flags.system_update = False
		return self.status

	def submit_approval(self):
		if self.revision_type == "No Change":
			frappe.throw(_("The revision does not change any amount"))
		return self._go("submit_approval")

	def approve(self):
		service.check_role("approve")
		if self.status != "Pending Approval":
			frappe.throw(_("A {0} revision cannot be applied").format(self.status.lower()))
		service.apply(self)
		self.status = "Applied"
		self.approved_by, self.approved_on = frappe.session.user, frappe.utils.now_datetime()
		self.flags.system_update = True
		self.save()
		return self.status

	def reject(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for rejecting the revision"))
		return self._go("reject", rejection_reason=reason)

	def reopen(self):
		return self._go("reopen")

	def cancel_request(self):
		return self._go("cancel")

	def reload_lines(self):
		if self.status not in rules.EDITABLE:
			frappe.throw(_("Only a draft revision can reload the budget lines"))
		service.load_lines(self, frappe.get_doc("NXG Project Budget", self.budget))
		self.save()

	def propose_from_boq(self):
		if self.status not in rules.EDITABLE:
			frappe.throw(_("Only a draft revision can be filled from a BOQ revision"))
		pending, held = service.propose_from_boq(self, frappe.get_doc("NXG Project Budget", self.budget))
		self.save()
		return {"boq_revisions": pending, "held": held}
