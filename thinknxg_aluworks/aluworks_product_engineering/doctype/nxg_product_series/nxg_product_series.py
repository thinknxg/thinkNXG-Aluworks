# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.limits import dimension_violations
from thinknxg_aluworks.utils.validators import series_errors


class NXGProductSeries(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		product_system: DF.Link
		series_code: DF.Data
		series_name: DF.Data
		material_technology: DF.Data | None
		brand: DF.Data | None
		disabled: DF.Check
		min_width_mm: DF.Float
		max_width_mm: DF.Float
		min_height_mm: DF.Float
		max_height_mm: DF.Float
		max_sash_weight_kg: DF.Float
		frame_depth_mm: DF.Float
		sash_depth_mm: DF.Float
		min_glass_thickness_mm: DF.Float
		max_glass_thickness_mm: DF.Float
	# end: auto-generated types

	def validate(self):
		throw_if_errors(series_errors(self.as_dict()))

	def check_dimensions(self, width_mm, height_mm):
		"""Violations of this series' limits for an opening (empty list = within limits)."""
		return dimension_violations(width_mm, height_mm, self.as_dict())
