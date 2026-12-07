# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.validators import hardware_derived, hardware_errors


class NXGHardwareMaster(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		hardware_code: DF.Data
		description: DF.Data | None
		hardware_type: Literal["Handle", "Lock", "Multipoint Lock", "Roller", "Hinge", "Stay", "Operator", "Cleat", "Stopper", "Brush Seal", "Screw", "Corner Cleat", "Drain Cap", "Track Cap", "Accessory", "Other"]
		material_technology: Literal["All", "Aluminium", "uPVC", "Wood"]
		brand: DF.Data | None
		colour_finish: DF.Link | None
		item: DF.Link | None
		disabled: DF.Check
		unique_key: DF.Data | None
		usage_basis: Literal["Per Opening", "Per Sash", "Per Panel", "Per Fixed Panel", "Per Metre Perimeter", "Per Metre Sash Perimeter"] | None
		max_sash_weight_kg: DF.Float
		purchase_rate: DF.Currency
	# end: auto-generated types

	def validate(self):
		values = self.as_dict()
		throw_if_errors(hardware_errors(values))
		self.update(hardware_derived(values))
		duplicate = frappe.db.get_value(
			"NXG Hardware Master", {"unique_key": self.unique_key, "name": ["!=", self.name or ""]}
		)
		if duplicate:
			frappe.throw(
				_("Hardware {0} already exists for this finish ({1})").format(self.hardware_code, duplicate),
				frappe.DuplicateEntryError,
			)
