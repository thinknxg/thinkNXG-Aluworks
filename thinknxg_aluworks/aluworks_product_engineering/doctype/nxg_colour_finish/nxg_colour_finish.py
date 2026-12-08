# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGColourFinish(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		finish_name: DF.Data
		finish_type: Literal["Powder Coating", "Anodizing", "Mill Finish", "Lamination", "Paint", "Wood Polish", "Wood Stain"]
		applicable_to: Literal["All", "Aluminium", "uPVC", "Wood"] | None
		default_rate: DF.Float
		default_rate_basis: Literal["Per Kg", "Per Metre"] | None
		ral_code: DF.Data | None
		hex_colour: DF.Color | None
		disabled: DF.Check
	# end: auto-generated types

	pass
