# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCuttingPiece(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		bar_no: DF.Int
		sequence: DF.Int
		profile: DF.Link | None
		colour_finish: DF.Link | None
		opening_ref: DF.Data | None
		element: DF.Data | None
		length_mm: DF.Float
		cut_angle: DF.Data | None
		position_mm: DF.Float
	# end: auto-generated types

	pass
