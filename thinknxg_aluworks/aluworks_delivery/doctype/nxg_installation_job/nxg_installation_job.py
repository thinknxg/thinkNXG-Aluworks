# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.delivery import service


class NXGInstallationJob(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		sales_order: DF.Link
		status: Literal["Scheduled", "In Progress", "Snagging", "Handover Pending", "Completed", "Cancelled"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		scheduled_start: DF.Date | None
		scheduled_end: DF.Date | None
		supervisor: DF.Link | None
		progress_percent: DF.Percent
		open_snags: DF.Int
		site_address: DF.SmallText | None
		openings: DF.Table[NXGInstallationOpening]
		crew: DF.Table[NXGInstallationCrew]
		customer_signatory: DF.Data | None
		handed_over_on: DF.Datetime | None
		handover_notes: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		service.check_job(self)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status not in ("Scheduled", "Cancelled"):
			frappe.throw(_("A job that has started cannot be deleted"))
