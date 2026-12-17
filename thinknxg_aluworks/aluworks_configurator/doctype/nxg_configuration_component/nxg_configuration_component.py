# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGConfigurationComponent(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		configuration_title: DF.Data | None
		element: DF.Data | None
		panel_no: DF.Int
		panel_type: DF.Data | None
		is_extra: DF.Check
		component_kind: Literal["Profile", "Glass", "Hardware", "Accessory"] | None
		profile_role: DF.Data | None
		description: DF.Data | None
		qty: DF.Float
		calc_qty: DF.Float
		qty_edited: DF.Check
		length_mm: DF.Float
		width_mm: DF.Float
		height_mm: DF.Float
		area_sqm: DF.Float
		cut_angle: DF.Data | None
		profile: DF.Link | None
		hardware: DF.Link | None
		item: DF.Link | None
		resolved: DF.Check
		note: DF.SmallText | None
		colour_finish: DF.Link | None
		finish_type: DF.Data | None
		finish_rate: DF.Float
		finish_basis: DF.Data | None
		finish_rate_source: DF.Data | None
	# end: auto-generated types

	pass
