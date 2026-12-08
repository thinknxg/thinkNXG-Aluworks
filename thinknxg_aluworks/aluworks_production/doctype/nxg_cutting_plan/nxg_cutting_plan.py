# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCuttingPlan(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		production_order: DF.Link
		sales_order: DF.Link | None
		status: Literal["Draft", "Released", "Cancelled"] | None
		company: DF.Link | None
		generated_on: DF.Datetime | None
		summary: DF.Table[NXGCuttingSummary]
		total_pieces: DF.Int
		new_bars: DF.Int
		offcut_bars: DF.Int
		waste_percent: DF.Percent
		offcuts_created: DF.Int
		glass_sheets_count: DF.Int
		glass_waste_percent: DF.Percent
		unplaced_count: DF.Int
		warnings: DF.SmallText | None
		bars: DF.Table[NXGCuttingBar]
		pieces: DF.Table[NXGCuttingPiece]
		glass_sheets: DF.Table[NXGGlassSheet]
		glass_pieces: DF.Table[NXGGlassPiece]
		released_on: DF.Datetime | None
		released_by: DF.Link | None
	# end: auto-generated types

	def on_trash(self):
		if not frappe.flags.nxg_cascade_delete and self.status == "Released":
			frappe.throw(_("A released cutting plan cannot be deleted. Reopen it first."))
