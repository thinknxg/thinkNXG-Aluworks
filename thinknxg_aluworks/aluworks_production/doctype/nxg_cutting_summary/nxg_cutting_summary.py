# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCuttingSummary(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		profile: DF.Link | None
		colour_finish: DF.Link | None
		item: DF.Link | None
		bar_length_mm: DF.Float
		pieces: DF.Int
		new_bars: DF.Int
		offcut_bars: DF.Int
		piece_length_m: DF.Float
		waste_percent: DF.Percent
		reusable_m: DF.Float
	# end: auto-generated types

	pass
