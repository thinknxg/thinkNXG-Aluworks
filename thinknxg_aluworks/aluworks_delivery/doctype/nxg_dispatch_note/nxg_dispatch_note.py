# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.delivery import service


class NXGDispatchNote(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		sales_order: DF.Link
		production_order: DF.Link | None
		status: Literal["Draft", "Dispatched", "Delivered", "Cancelled"] | None
		company: DF.Link | None
		customer: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		dispatch_date: DF.Date
		vehicle_no: DF.Data | None
		driver_name: DF.Data | None
		driver_phone: DF.Data | None
		delivery_address: DF.SmallText | None
		lines: DF.Table[NXGDispatchLine]
		delivery_note: DF.Link | None
		dispatched_on: DF.Datetime | None
		received_by: DF.Data | None
		received_on: DF.Datetime | None
		remarks: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		service.check_note(self)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status in ("Dispatched", "Delivered"):
			frappe.throw(_("A {0} dispatch note cannot be deleted. Cancel it first.").format(self.status.lower()))
