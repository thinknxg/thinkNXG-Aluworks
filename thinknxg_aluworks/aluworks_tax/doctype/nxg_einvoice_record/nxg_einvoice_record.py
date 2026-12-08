# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document



class NXGEInvoiceRecord(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		sales_invoice: DF.Link
		company: DF.Link | None
		customer_name: DF.Data | None
		status: Literal["Draft", "Not Ready", "Ready", "Handed Over"] | None
		country: DF.Link | None
		scheme: DF.Data | None
		problems: DF.SmallText | None
		payload: DF.Code | None
		handed_over_on: DF.Datetime | None
		handler: DF.Data | None
		external_reference: DF.Data | None
	# end: auto-generated types

	def validate(self):
		self.title = f"{self.sales_invoice} e-invoice"

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status == "Handed Over":
			frappe.throw(_("A handed-over e-invoice record cannot be deleted"))
