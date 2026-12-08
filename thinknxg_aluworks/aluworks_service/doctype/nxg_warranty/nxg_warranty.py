# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.aftersales import service


class NXGWarranty(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		installation_job: DF.Link | None
		sales_order: DF.Link | None
		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		status: Literal["Active", "Expired", "Void"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		terms: DF.Link
		start_date: DF.Date
		frame_until: DF.Date | None
		glass_until: DF.Date | None
		hardware_until: DF.Date | None
		finish_until: DF.Date | None
		installation_until: DF.Date | None
		last_cover_date: DF.Date | None
		terms_text: DF.SmallText | None
		void_reason: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		service.compute_warranty(self)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and frappe.db.exists("NXG Service Request", {"warranty": self.name}):
			frappe.throw(_("Service requests exist for this warranty. Void it instead of deleting."))
