# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.production import service


class NXGProductionOrder(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		sales_order: DF.Link
		nxg_quotation: DF.Link | None
		enquiry: DF.Link | None
		status: Literal["Draft", "Planned", "Released", "In Progress", "Completed", "Cancelled"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		due_date: DF.Date | None
		cutting_plan: DF.Link | None
		requirement: DF.Link | None
		progress_percent: DF.Percent
		openings: DF.Table[NXGProductionOpening]
		issue_warehouse: DF.Link | None
		stock_entry: DF.Link | None
		wip_warehouse: DF.Link | None
		fg_warehouse: DF.Link | None
		notes: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		service.check(self)

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status in ("Released", "In Progress", "Completed"):
			frappe.throw(_("A {0} production order cannot be deleted").format(self.status.lower()))
		if self.cutting_plan and frappe.db.exists("NXG Cutting Plan", self.cutting_plan):
			frappe.db.set_value("NXG Production Order", self.name, "cutting_plan", None)
			frappe.delete_doc("NXG Cutting Plan", self.cutting_plan, ignore_permissions=True, force=True)
