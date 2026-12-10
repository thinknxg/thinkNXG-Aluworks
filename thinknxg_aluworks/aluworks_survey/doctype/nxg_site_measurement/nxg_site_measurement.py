# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGSiteMeasurement(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		building: DF.Data | None
		floor: DF.Data
		room: DF.Data | None
		opening_series: DF.Data | None
		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"]
		opening_ref: DF.Data | None
		quantity: DF.Int
		unit: Literal["mm", "cm", "in"]
		width: DF.Float
		height: DF.Float
		width_mm: DF.Float
		height_mm: DF.Float
		product_system: DF.Link | None
		product_series: DF.Link | None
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

	pass
