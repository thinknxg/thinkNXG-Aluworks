# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.aftersales import service


class NXGServiceRequest(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		warranty: DF.Link
		sales_order: DF.Link | None
		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		status: Literal["Open", "Scheduled", "In Progress", "Resolved", "Closed", "Cancelled"] | None
		priority: Literal["Low", "Medium", "High", "Urgent"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		reported_on: DF.Date
		component: Literal["Frame", "Glass", "Hardware", "Finish", "Installation", "Other"]
		description: DF.SmallText
		verdict: Literal["Not Checked", "In Warranty", "Out of Warranty"] | None
		verdict_note: DF.SmallText | None
		chargeable: DF.Check
		charge_reason: DF.SmallText | None
		charge_amount: DF.Currency
		visits: DF.Table[NXGServiceVisit]
		resolution: DF.SmallText | None
		resolved_on: DF.Date | None
		sales_invoice: DF.Link | None
	# end: auto-generated types

	def validate(self):
		service.check_request(self)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status not in ("Open", "Cancelled"):
			frappe.throw(_("A request that has been worked on cannot be deleted"))
