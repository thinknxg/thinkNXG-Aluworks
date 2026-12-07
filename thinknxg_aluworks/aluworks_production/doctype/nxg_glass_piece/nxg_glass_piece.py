# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGGlassPiece(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		sheet_no: DF.Int
		glass_specification: DF.Link | None
		opening_ref: DF.Data | None
		element: DF.Data | None
		width_mm: DF.Float
		height_mm: DF.Float
		x_mm: DF.Float
		y_mm: DF.Float
		rotated: DF.Check
	# end: auto-generated types

	pass
