# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.validators import glass_validate


class NXGGlassSpecification(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		spec_name: DF.Data
		glass_type: Literal["Clear", "Toughened", "Laminated", "Double Glazing (IGU)", "Triple Glazing (IGU)", "Reflective", "Tinted", "Frosted", "Acoustic", "Fire-Rated"]
		composition: DF.Data | None
		thickness_mm: DF.Float
		pane_count: DF.Int
		sheet_width_mm: DF.Float
		sheet_height_mm: DF.Float
		weight_kg_per_sqm: DF.Float
		item: DF.Link | None
		disabled: DF.Check
		edge_processing: Literal["None", "Seamed", "Flat Polished", "Pencil Polished", "Bevelled"] | None
		is_tempered: DF.Check
		is_laminated: DF.Check
		interlayer_thickness_mm: DF.Float
		spacer_type: DF.Data | None
		gas_fill: Literal["Air", "Argon"] | None
		purchase_rate_per_sqm: DF.Currency
	# end: auto-generated types

	def validate(self):
		derived, errors = glass_validate(self.as_dict())
		throw_if_errors(errors)
		self.update(derived)
