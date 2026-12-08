# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document



class NXGQCInspection(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		production_order: DF.Link
		sales_order: DF.Link | None
		project_opening: DF.Link
		opening_ref: DF.Data | None
		quantity: DF.Int
		stage: Literal["Fabrication", "Final"]
		attempt: DF.Int
		status: Literal["Open", "Passed", "Failed"] | None
		company: DF.Link | None
		template: DF.Link | None
		lines: DF.Table[NXGQCResultLine]
		failed_checks: DF.SmallText | None
		remarks: DF.SmallText | None
		inspector: DF.Link | None
		inspected_on: DF.Datetime | None
	# end: auto-generated types

	def validate(self):
		if not self.is_new():
			before = self.get_doc_before_save()
			if before and before.status != "Open" and not self.flags.in_nxg_complete:
				frappe.throw(_("A completed inspection cannot be changed. Make a new inspection after the rework."))
		self.title = f"{self.opening_ref} {self.stage} #{self.attempt or 1}"

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status != "Open":
			frappe.throw(_("A completed inspection cannot be deleted"))
