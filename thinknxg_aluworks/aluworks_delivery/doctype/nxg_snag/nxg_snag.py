# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.delivery import service


class NXGSnag(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		installation_job: DF.Link
		company: DF.Link | None
		sales_order: DF.Link | None
		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		severity: Literal["Minor", "Major", "Critical"]
		status: Literal["Open", "Fixed", "Closed"] | None
		reported_on: DF.Datetime | None
		description: DF.SmallText
		resolution: DF.SmallText | None
		fixed_by: DF.Link | None
		fixed_on: DF.Datetime | None
		closed_by: DF.Link | None
		closed_on: DF.Datetime | None
	# end: auto-generated types

	def validate(self):
		job = frappe.db.get_value("NXG Installation Job", self.installation_job, ["sales_order", "status"], as_dict=True)
		if not job:
			frappe.throw(_("Installation job {0} was not found").format(self.installation_job))
		self.sales_order = job.sales_order
		if self.is_new():
			self.reported_on = frappe.utils.now_datetime()
			if job.status in ("Completed", "Cancelled"):
				frappe.throw(_("The job is {0}. Raise a service request instead.").format(job.status.lower()))
		if self.project_opening:
			self.opening_ref = frappe.db.get_value("NXG Project Opening", self.project_opening, "opening_ref")
		self.title = f"{self.opening_ref or job.sales_order}: {(self.description or '')[:40]}"

	def on_update(self):
		service.refresh_job(self.installation_job)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status != "Open":
			frappe.throw(_("A snag that has been fixed or closed cannot be deleted"))
