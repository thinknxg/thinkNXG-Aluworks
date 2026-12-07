# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.validators import profile_derived, profile_errors


class NXGProfileMaster(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		profile_code: DF.Data
		material_technology: Literal["Aluminium", "uPVC", "Wood"]
		profile_role: Literal["Frame", "Sash", "Mullion", "Transom", "Interlock", "Track", "Bead", "Gasket", "Cover Profile", "Adapter", "Reinforcement", "Stile", "Rail", "Moulding", "Other"]
		description: DF.Data | None
		product_series: DF.Link | None
		brand: DF.Data | None
		colour_finish: DF.Link | None
		item: DF.Link | None
		disabled: DF.Check
		unique_key: DF.Data | None
		width_mm: DF.Float
		depth_mm: DF.Float
		wall_thickness_mm: DF.Float
		weight_per_metre_kg: DF.Float
		standard_length_mm: DF.Float
		weight_per_bar_kg: DF.Float
		chambers: DF.Int
		reinforcement_required: DF.Check
		reinforcement_profile: DF.Link | None
		timber_species: DF.Data | None
		timber_grade: DF.Data | None
		moisture_content_percent: DF.Percent
		purchase_rate_per_kg: DF.Currency
		purchase_rate_per_metre: DF.Currency
	# end: auto-generated types

	def validate(self):
		values = self.as_dict()
		throw_if_errors(profile_errors(values, self.name))
		self.update(profile_derived(values))
		duplicate = frappe.db.get_value(
			"NXG Profile Master", {"unique_key": self.unique_key, "name": ["!=", self.name or ""]}
		)
		if duplicate:
			frappe.throw(
				_("Profile {0} already exists for this series and finish ({1})").format(self.profile_code, duplicate),
				frappe.DuplicateEntryError,
			)
