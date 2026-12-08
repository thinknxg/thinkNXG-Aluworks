# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt


class NXGOffcut(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		profile: DF.Link
		colour_finish: DF.Link | None
		length_mm: DF.Float
		status: Literal["Available", "Used", "Scrapped", "Cancelled"] | None
		company: DF.Link | None
		rack: DF.Data | None
		source_plan: DF.Link | None
		source_order: DF.Link | None
		used_in_plan: DF.Link | None
		notes: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		if flt(self.length_mm) <= 0:
			frappe.throw(_("The length of an offcut must be more than 0"))
		self.title = f"{self.profile} {flt(self.length_mm):g} mm"

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status == "Used":
			frappe.throw(_("A used offcut cannot be deleted"))
