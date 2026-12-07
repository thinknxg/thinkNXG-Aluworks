# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.survey import row_errors


class NXGProjectOpening(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		opening_ref: DF.Data
		enquiry: DF.Link
		status: Literal["Active", "Superseded", "Cancelled"]
		opening_key: DF.Data | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		source_survey: DF.Link | None
		revision: DF.Int
		active_configuration: DF.Link | None
		building: DF.Data | None
		floor: DF.Data | None
		room: DF.Data | None
		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"]
		product_system: DF.Link | None
		product_series: DF.Link | None
		quantity: DF.Int
		width_mm: DF.Float
		height_mm: DF.Float
		area_sqm: DF.Float
		wall_thickness_mm: DF.Float
		sill_level_mm: DF.Float
		lintel_level_mm: DF.Float
		installation_type: Literal["Inside Reveal", "Outside Reveal", "Face Fix", "Between Walls", "Curtain Wall Anchor", "Other"] | None
		opening_direction: Literal["Left Hand", "Right Hand", "Centre Opening", "Bi-Parting", "Fixed", "Not Applicable"] | None
		frame_requirement: Literal["Frame Required", "Existing Frame", "Subframe / Liner Required", "No Frame"] | None
		site_conditions: DF.SmallText | None
		photo: DF.AttachImage | None
		sketch: DF.Attach | None
		remarks: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		row = {
			"floor": self.floor, "opening_ref": self.opening_ref, "unit": "mm", "width": self.width_mm,
			"height": self.height_mm, "quantity": self.quantity, "wall_thickness_mm": self.wall_thickness_mm,
			"sill_level_mm": self.sill_level_mm, "lintel_level_mm": self.lintel_level_mm,
		}
		throw_if_errors(row_errors(row, 1))
		self.area_sqm = round((self.width_mm or 0) * (self.height_mm or 0) / 1_000_000.0, 3)
		if not self.opening_key:
			from thinknxg_aluworks.utils.survey import opening_key

			self.opening_key = opening_key(self.enquiry, self.as_dict())
		if not self.flags.from_survey and not self.is_new():
			before = self.get_doc_before_save()
			if before and (before.width_mm != self.width_mm or before.height_mm != self.height_mm):
				self.revision = (before.revision or 1) + 1
