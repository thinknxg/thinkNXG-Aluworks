# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.desk.form import assign_to
from thinknxg_aluworks.prospecting import service as prospecting
from thinknxg_aluworks.utils.enquiry_rules import enquiry_errors, follow_up_summary, transition_allowed
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGEnquiry(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		company: DF.Link
		enquiry_date: DF.Date
		status: Literal["Open", "Survey Pending", "Survey Done", "Estimation", "Quoted", "Negotiation", "Won", "Lost", "On Hold"]
		sales_representative: DF.Link | None
		enquiry_source: DF.Link | None
		currency: DF.Link | None
		active_estimate: DF.Link | None
		active_quotation: DF.Link | None
		customer: DF.Link | None
		lead: DF.Link | None
		prospect: DF.Link | None
		customer_name: DF.Data
		contact_person: DF.Data | None
		mobile_no: DF.Data | None
		email_id: DF.Data | None
		project_name: DF.Data
		project_location: DF.Data | None
		project_type: Literal["Residential", "Commercial", "Industrial", "Institutional", "Hospitality", "Government", "Builder Projects"]
		architect_consultant: DF.Data | None
		contractor: DF.Data | None
		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"] | None
		material_type: Literal["Aluminium", "uPVC", "Wood", "Mixed"]
		expected_order_date: DF.Date | None
		estimated_project_value: DF.Currency
		items: DF.Table[NXGEnquiryItem]
		next_follow_up_date: DF.Date | None
		last_contacted_on: DF.Date | None
		follow_ups: DF.Table[NXGEnquiryFollowUp]
		lost_reason: DF.Link | None
		lost_remarks: DF.SmallText | None
		remarks: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		values = self.as_dict()
		throw_if_errors(enquiry_errors(values))
		before = self.get_doc_before_save()
		if before and not transition_allowed(before.status, self.status):
			frappe.throw(_("Status cannot change from {0} to {1}").format(before.status, self.status))
		self.update(follow_up_summary(values))
		if self.status != "Lost":
			self.lost_reason = None
			self.lost_remarks = None
		self.ensure_lead_and_prospect()

	def ensure_lead_and_prospect(self):
		"""Every enquiry is made on its own new Lead, and that Lead is recorded in a Prospect."""
		if self.customer and not self.customer_name:
			self.customer_name = frappe.db.get_value("Customer", self.customer, "customer_name")
		prospecting.check_lead_unique(self)
		self.lead, self.prospect = prospecting.ensure_for_enquiry(self)

	def on_update(self):
		self.sync_assignment()

	def sync_assignment(self):
		"""Keep exactly one open assignment: the sales representative."""
		if not self.sales_representative:
			return
		before = self.get_doc_before_save()
		if before and before.sales_representative == self.sales_representative:
			return
		assign_to.clear(self.doctype, self.name, ignore_permissions=True)
		assign_to.add(
			{
				"assign_to": [self.sales_representative], "doctype": self.doctype, "name": self.name,
				"description": _("Enquiry {0}: {1}").format(self.name, self.project_name),
			}
		)
