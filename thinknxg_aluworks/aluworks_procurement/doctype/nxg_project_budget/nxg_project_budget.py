# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt

from thinknxg_aluworks.budget import rules, service


class NXGProjectBudget(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		project: DF.Link
		project_revision: DF.Link | None
		sales_order: DF.Link | None
		boq: DF.Link | None
		status: Literal["Draft", "Pending Review", "Pending Approval", "Approved", "Rejected", "Closed", "Cancelled"] | None
		company: DF.Link
		customer_name: DF.Data | None
		currency: DF.Link | None
		budget_date: DF.Date
		prepared_by: DF.Link | None
		checked_by: DF.Link | None
		approved_by: DF.Link | None
		revision_no: DF.Int
		lines: DF.Table[NXGBudgetLine]
		total_budget: DF.Currency
		total_committed: DF.Currency
		total_actual: DF.Currency
		total_balance: DF.Currency
		warning_percent: DF.Percent
		over_budget_action: Literal["Warn", "Block"] | None
		last_refreshed: DF.Datetime | None
		revisions: DF.Table[NXGBudgetRevision]
		remarks: DF.SmallText | None
		rejection_reason: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		self.check_project()
		if not self.title:
			self.title = f"{self.project} budget"
		if self.is_new():
			self.prepared_by = frappe.session.user
		self.check_locked()
		self.check_lines()
		service.recalculate(self)
		clash = service.active_budget(self.project, exclude=self.name) if self.status in rules.ACTIVE else []
		if clash:
			frappe.throw(_("{0} already budgets this project").format(", ".join(clash)))

	def check_project(self):
		project = frappe.db.get_value("Project", self.project, ["company", "customer"], as_dict=True)
		if not project:
			frappe.throw(_("Project {0} not found").format(self.project))
		if project.company and project.company != self.company:
			frappe.throw(_("Project {0} belongs to {1}, not {2}").format(self.project, project.company, self.company))
		self.currency = frappe.db.get_value("Company", self.company, "default_currency")
		self.customer_name = frappe.db.get_value("Customer", project.customer, "customer_name") if project.customer else self.customer_name

	def check_lines(self):
		for row in self.lines:
			if flt(row.budget_amount) < 0:
				frappe.throw(_("Row {0}: the budget cannot be negative").format(row.idx))
			if frappe.db.get_value("NXG Budget Head", row.budget_head, "disabled"):
				frappe.throw(_("Row {0}: budget head {1} is disabled").format(row.idx, row.budget_head))

	def check_locked(self):
		if self.is_new() or self.flags.system_update:
			return
		old = self.get_doc_before_save()
		if not old or (old.status in rules.EDITABLE and self.status in rules.EDITABLE):
			return
		if service.snapshot(old) != service.snapshot(self):
			frappe.throw(_("This budget is {0}. Its lines cannot be changed. Revise it first.").format(old.status.lower()))

	def _go(self, action, **kw):
		service.check_role(action)
		target = rules.next_status(self.status, action)
		if not target:
			frappe.throw(_("A {0} budget cannot do this").format(self.status.lower()))
		self.status = target
		for k, v in kw.items():
			self.set(k, v)
		self.flags.system_update = True
		try:
			self.save()
		finally:
			self.flags.system_update = False
		return self.status

	def submit_review(self):
		if not self.lines:
			frappe.throw(_("Add budget lines before sending the budget for review"))
		return self._go("submit_review", prepared_by=frappe.session.user)

	def send_approval(self):
		if flt(self.total_budget) <= 0:
			frappe.throw(_("The budget has no amount"))
		return self._go("send_approval", checked_by=frappe.session.user)

	def approve(self):
		return self._go("approve", approved_by=frappe.session.user, rejection_reason=None)

	def reject(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for rejecting the budget"))
		return self._go("reject", rejection_reason=reason)

	def reopen(self):
		return self._go("reopen")

	def revise(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for revising the budget"))
		self.append("revisions", {"revision_no": flt(self.revision_no) + 1, "revised_by": frappe.session.user, "revised_on": frappe.utils.now_datetime(),
								  "reason": reason, "total_before": self.total_budget})
		self.revision_no = flt(self.revision_no) + 1
		return self._go("revise", approved_by=None, checked_by=None)

	def close_budget(self):
		return self._go("close")

	def cancel_budget(self):
		return self._go("cancel")

	def update_from_boq(self):
		changes = service.update_from_boq(self)
		self.save()
		return [{"description": d, "old": o, "new": n} for d, o, n in changes]

	def refresh_costs(self):
		if self.status != "Approved":
			frappe.throw(_("Costs are monitored on an approved budget"))
		service.refresh_budget(self.name)
		self.reload()
		return service.alerts(self)
