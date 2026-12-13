# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.revision import rules, service


class NXGProjectRevision(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		project: DF.Link
		revision_no: DF.Int
		previous_revision: DF.Link | None
		status: Literal["Draft", "Pending Approval", "Approved", "Rejected", "Closed", "Cancelled"] | None
		is_current: DF.Check
		company: DF.Link | None
		customer_name: DF.Data | None
		currency: DF.Link | None
		revision_date: DF.Date
		revision_type: Literal["Client Variation", "Design Change", "Scope Addition", "Scope Omission", "Price Escalation", "Other"]
		nxg_quotation: DF.Link | None
		reason: DF.SmallText
		summary: DF.SmallText | None
		financial_impact: DF.Currency
		material_impact: DF.Currency
		quantity_impact: DF.Float
		created_by: DF.Link | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		rejection_reason: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		self.check_project()
		if self.is_new():
			service.lock_project(self.project)
			self.revision_no = service.next_number(self.project)
			self.previous_revision = service.previous_revision(self.project)
			self.status = "Draft"
			self.created_by = frappe.session.user
		self.title = f"{self.project} Rev {self.revision_no}"
		self.check_locked()
		if not (self.reason or "").strip():
			frappe.throw(_("Give the reason for the revision"))
		if self.status in rules.ACTIVE:
			other = service.active_revision(self.project, exclude=self.name)
			if other:
				frappe.throw(_("{0} is still open for this project. Approve, reject or cancel it first.").format(", ".join(other)))

	def check_project(self):
		project = frappe.db.get_value("Project", self.project, ["company", "customer"], as_dict=True)
		if not project:
			frappe.throw(_("Project {0} not found").format(self.project))
		self.company = project.company or self.company
		if not self.company:
			frappe.throw(_("Project {0} has no Company").format(self.project))
		self.currency = frappe.db.get_value("Company", self.company, "default_currency")
		self.customer_name = frappe.db.get_value("Customer", project.customer, "customer_name") if project.customer else self.customer_name

	def check_locked(self):
		if self.is_new() or self.flags.system_update:
			return
		old = self.get_doc_before_save()
		if not old:
			return
		if old.project != self.project and service.records_of(self.name):
			frappe.throw(_("The project cannot change once records are booked to this revision"))
		if old.status not in rules.EDITABLE:
			keys = ("reason", "revision_type", "summary", "financial_impact", "quantity_impact", "material_impact", "nxg_quotation", "revision_date", "project")
			if any(old.get(k) != self.get(k) for k in keys):
				frappe.throw(_("This revision is {0}. It cannot be edited.").format(old.status.lower()))

	def on_trash(self):
		records = service.records_of(self.name)
		if records:
			frappe.throw(_("{0} has records ({1}) and cannot be deleted").format(self.name, ", ".join(f"{n} {dt}" for dt, n in records)))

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
		service.refresh_current(self.project)
		self.reload()
		return self.status

	def submit_approval(self):
		return self._go("submit_approval")

	def approve(self):
		return self._go("approve", approved_by=frappe.session.user, approved_on=frappe.utils.now_datetime(), rejection_reason=None)

	def reject(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for rejecting the revision"))
		return self._go("reject", rejection_reason=reason)

	def reopen(self):
		return self._go("reopen")

	def close_revision(self):
		return self._go("close")

	def cancel_revision(self):
		records = service.records_of(self.name)
		if records:
			frappe.throw(_("{0} has records ({1}) and cannot be cancelled").format(self.name, ", ".join(f"{n} {dt}" for dt, n in records)))
		return self._go("cancel")
