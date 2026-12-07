# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCuttingBar(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		bar_no: DF.Int
		profile: DF.Link | None
		colour_finish: DF.Link | None
		source: Literal["New Bar", "Offcut"] | None
		offcut: DF.Link | None
		stock_length_mm: DF.Float
		cuts: DF.SmallText | None
		piece_count: DF.Int
		used_mm: DF.Float
		loss_mm: DF.Float
		remainder_mm: DF.Float
		remainder_kind: Literal["None", "Scrap", "Reusable Offcut"] | None
	# end: auto-generated types

	pass
