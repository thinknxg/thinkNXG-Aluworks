# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.layout import template_errors


class NXGLayoutTemplate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		template_name: DF.Data
		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"] | None
		applicable_technology: Literal["All", "Aluminium", "uPVC", "Wood"]
		disabled: DF.Check
		columns: DF.Int
		rows: DF.Int
		frame_face_mm: DF.Float
		mullion_face_mm: DF.Float
		panels: DF.Table[NXGLayoutPanel]
		description: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		throw_if_errors(template_errors(self.as_dict()))
