# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCalculationRuleLine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		component_kind: Literal["Profile", "Glass", "Hardware", "Accessory"]
		profile_role: Literal["Frame", "Sash", "Mullion", "Transom", "Interlock", "Track", "Bead", "Gasket", "Cover Profile", "Adapter", "Reinforcement", "Stile", "Rail", "Moulding", "Other"] | None
		profile_code: DF.Data | None
		hardware_type: Literal["Handle", "Lock", "Multipoint Lock", "Roller", "Hinge", "Stay", "Operator", "Cleat", "Stopper", "Brush Seal", "Screw", "Corner Cleat", "Drain Cap", "Track Cap", "Accessory", "Other"] | None
		hardware_code: DF.Data | None
		item: DF.Link | None
		description: DF.Data | None
		qty_formula: DF.Data | None
		length_formula: DF.Data | None
		width_formula: DF.Data | None
		height_formula: DF.Data | None
		cut_angle: Literal["90", "45"] | None
		condition: DF.Data | None
	# end: auto-generated types

	pass
