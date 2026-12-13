# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt

from thinknxg_aluworks.boq import rules, service


class NXGProjectBOQ(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		project: DF.Link | None
		project_revision: DF.Link | None
		sales_order: DF.Link
		nxg_quotation: DF.Link | None
		enquiry: DF.Link | None
		estimate: DF.Link | None
		status: Literal["Draft", "Pending Review", "Pending Approval", "Approved", "Rejected", "Material Request Created", "Partially Procured", "Completed", "Cancelled"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		currency: DF.Link | None
		boq_date: DF.Date
		required_by: DF.Date | None
		project_manager: DF.Link | None
		prepared_by: DF.Link | None
		checked_by: DF.Link | None
		approved_by: DF.Link | None
		revision_no: DF.Int
		items: DF.Table[NXGBOQItem]
		total_items: DF.Int
		total_qty: DF.Float
		total_amount: DF.Currency
		unpriced_items: DF.Int
		sources: DF.Table[NXGBOQSource]
		revisions: DF.Table[NXGBOQRevision]
		remarks: DF.SmallText | None
		rejection_reason: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		self.check_order()
		if not self.title:
			self.title = f"{self.sales_order} BOQ"
		if self.is_new():
			self.prepared_by = frappe.session.user
		if not self.project:
			self.project = service.ensure_project(self.sales_order)
		self.check_locked()
		self.check_rows()
		before = {}
		if not self.is_new():
			old = self.get_doc_before_save()
			before = {r.name: {"rate": r.rate, "rate_source": r.rate_source} for r in (old.items if old else [])}
		service.recalculate(self, before)
		self.check_duplicate_sources()

	def check_order(self):
		facts = frappe.db.get_value("Sales Order", self.sales_order, ["company", "customer_name", "currency", "docstatus", "delivery_date"], as_dict=True)
		if not facts or facts.docstatus == 2:
			frappe.throw(_("Sales Order {0} is not open").format(self.sales_order))
		self.company, self.customer_name, self.currency = facts.company, facts.customer_name, facts.currency
		link = frappe.db.get_value("NXG Material Requirement", {"sales_order": self.sales_order}, ["nxg_quotation", "enquiry", "estimate"], as_dict=True)
		if link:
			self.nxg_quotation, self.enquiry, self.estimate = link.nxg_quotation, link.enquiry, link.estimate
		if not self.required_by:
			self.required_by = facts.delivery_date

	def check_rows(self):
		seen = {}
		for row in self.items:
			if flt(row.additional_qty) < 0:
				frappe.throw(_("Row {0}: the additional quantity cannot be negative").format(row.idx))
			key = (row.item_code, row.warehouse or "")
			if key in seen:
				frappe.throw(_("Row {0}: {1} is already on row {2} for this warehouse. Raise the quantity there instead.").format(row.idx, row.item_code, seen[key]))
			seen[key] = row.idx
			if flt(row.shortage_qty) + flt(row.additional_qty) <= 0:
				frappe.throw(_("Row {0}: {1} has no quantity").format(row.idx, row.item_code))

	def check_duplicate_sources(self):
		for name in {s.requirement for s in self.sources if s.requirement}:
			clash = service.active_boqs(name, exclude=self.name)
			if clash:
				frappe.throw(_("{0} is already in {1}").format(name, ", ".join(clash)))

	def fetch_requirements(self, requirements):
		result = service.fetch_requirements(self, requirements)
		self.save()
		return result

	def apply_refresh(self, keys):
		changed = service.apply_refresh(self, keys)
		self.save()
		return changed

	def check_locked(self):
		"""After Pending Review the rows are frozen; use Revise to change an approved BOQ."""
		if self.is_new() or self.flags.system_update:
			return
		old = self.get_doc_before_save()
		if not old or old.status in rules.EDITABLE and self.status in rules.EDITABLE:
			return
		if service.snapshot(old) != service.snapshot(self) or len(old.sources) != len(self.sources):
			frappe.throw(_("This BOQ is {0}. Its materials cannot be changed. Revise it first.").format(old.status.lower()))

	def _go(self, action, **kw):
		service.check_role(action, self)
		target = rules.next_status(self.status, action)
		if not target:
			frappe.throw(_("A {0} BOQ cannot do this").format(self.status.lower()))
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
		if not self.items:
			frappe.throw(_("Add materials before sending the BOQ for review"))
		return self._go("submit_review", prepared_by=frappe.session.user)

	def send_approval(self):
		if self.unpriced_items:
			frappe.throw(_("{0} item(s) have no rate. Price every item before approval.").format(self.unpriced_items))
		return self._go("send_approval", checked_by=frappe.session.user)

	def approve(self):
		if self.unpriced_items:
			frappe.throw(_("{0} item(s) have no rate.").format(self.unpriced_items))
		return self._go("approve", approved_by=frappe.session.user, rejection_reason=None)

	def reject(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for rejecting the BOQ"))
		return self._go("reject", rejection_reason=reason)

	def reopen(self):
		return self._go("reopen")

	def revise(self, reason=None):
		if not (reason or "").strip():
			frappe.throw(_("Give a reason for revising the BOQ"))
		if service.live_material_requests(self.name):
			frappe.throw(_("Material Requests exist for this BOQ ({0}). Cancel them before revising.").format(", ".join(service.live_material_requests(self.name))))
		self.append("revisions", {"revision_no": flt(self.revision_no) + 1, "revised_by": frappe.session.user, "revised_on": frappe.utils.now_datetime(),
								  "reason": reason, "total_before": self.total_amount})
		self.revision_no = flt(self.revision_no) + 1
		return self._go("revise", approved_by=None, checked_by=None)

	def cancel_boq(self):
		live = service.live_material_requests(self.name)
		if live:
			frappe.throw(_("Cancel its Material Requests first: {0}").format(", ".join(live)))
		return self._go("cancel")

	def create_material_request(self):
		return service.create_material_request(self)
