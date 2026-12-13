# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt

from thinknxg_aluworks.boq import revision_rules as rules
from thinknxg_aluworks.boq import revision_service as service
from thinknxg_aluworks.revision import rules as project_revision_rules


class NXGBOQRevisionRequest(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		boq: DF.Link
		project: DF.Link | None
		project_revision: DF.Link | None
		status: Literal["Draft", "Pending Approval", "Applied", "Rejected", "Cancelled"] | None
		revision_no: DF.Int
		company: DF.Link | None
		currency: DF.Link | None
		reason: DF.SmallText
		items: DF.Table[NXGBOQRevisionItem]
		previous_total: DF.Currency
		revised_total: DF.Currency
		net_variation: DF.Currency
		variation_percent: DF.Percent
		positive_variation: DF.Currency
		negative_variation: DF.Currency
		added_count: DF.Int
		modified_count: DF.Int
		removed_count: DF.Int
		unchanged_count: DF.Int
		prepared_by: DF.Link | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		rejection_reason: DF.SmallText | None
		budget_revision: DF.Link | None
	# end: auto-generated types

	def validate(self):
		boq = self.check_boq()
		if self.is_new():
			service.lock_boq(self.boq)
			self.status = "Draft"
			self.prepared_by = frappe.session.user
			if not self.items:
				service.load_rows(self, boq)
		other = service.open_requests(self.boq, exclude=self.name)
		if self.status in rules.OPEN and other:
			frappe.throw(_("{0} is still open for this BOQ. Apply, reject or cancel it first.").format(", ".join(other)))
		self.revision_no = flt(boq.revision_no) + 1 if self.status != "Applied" else self.revision_no
		self.title = f"{self.boq} Rev {self.revision_no}"
		self.check_project_revision(boq)
		self.check_locked()
		if not (self.reason or "").strip():
			frappe.throw(_("Give the reason for the revision"))
		if self.status in rules.EDITABLE:
			service.refresh_old(self, boq)
			service.evaluate(self, boq)

	def check_boq(self):
		boq = frappe.get_doc("NXG Project BOQ", self.boq)
		if self.status in rules.OPEN and boq.status not in service.APPLY_STATES:
			frappe.throw(_("BOQ {0} is {1}. Only an approved BOQ can be revised.").format(boq.name, boq.status.lower()))
		self.project, self.company, self.currency = boq.project, boq.company, boq.currency
		return boq

	def check_project_revision(self, boq):
		if not self.project_revision:
			return
		rev = frappe.db.get_value("NXG Project Revision", self.project_revision, ["project", "status"], as_dict=True)
		if not rev:
			frappe.throw(_("Project Revision {0} does not exist").format(self.project_revision))
		problem = project_revision_rules.posting_problem(rev.status, "NXG Project BOQ", rev.project, boq.project)
		if problem == "project":
			frappe.throw(_("Project Revision {0} belongs to project {1}, not {2}").format(self.project_revision, rev.project, boq.project))
		if problem == "status" and self.status in rules.OPEN:
			frappe.throw(_("Project Revision {0} is {1}. It must be approved before BOQ changes are booked to it.").format(self.project_revision, rev.status.lower()))

	def check_locked(self):
		if self.is_new() or self.flags.system_update:
			return
		old = self.get_doc_before_save()
		if not old or old.status in rules.EDITABLE:
			return
		sig = lambda d: (d.reason, d.project_revision, [(r.boq_row, r.item_code, r.warehouse, flt(r.new_qty), flt(r.new_rate), r.remove) for r in d.items])
		if sig(old) != sig(self):
			frappe.throw(_("This revision is {0}. It cannot be edited.").format(old.status.lower()))

	def on_trash(self):
		if self.status == "Applied":
			frappe.throw(_("An applied revision is part of the BOQ history and cannot be deleted"))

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
		if not any(r.change_type != "Unchanged" for r in self.items):
			frappe.throw(_("The revision does not change anything"))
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
		service.refresh_revision_impact(self.project_revision)
		return self.status

	def reject(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for rejecting the revision"))
		return self._go("reject", rejection_reason=reason)

	def reopen(self):
		return self._go("reopen")

	def cancel_request(self):
		return self._go("cancel")

	def reload_rows(self):
		if self.status not in rules.EDITABLE:
			frappe.throw(_("Only a draft revision can reload the BOQ rows"))
		service.load_rows(self, frappe.get_doc("NXG Project BOQ", self.boq))
		self.save()
