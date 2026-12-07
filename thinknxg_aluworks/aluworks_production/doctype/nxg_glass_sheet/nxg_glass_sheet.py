# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGGlassSheet(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		sheet_no: DF.Int
		glass_specification: DF.Link | None
		sheet_width_mm: DF.Float
		sheet_height_mm: DF.Float
		piece_count: DF.Int
		used_area_sqm: DF.Float
		utilisation_percent: DF.Percent
	# end: auto-generated types

	pass
