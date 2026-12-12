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
