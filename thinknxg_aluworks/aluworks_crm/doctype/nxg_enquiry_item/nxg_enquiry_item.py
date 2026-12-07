# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEnquiryItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"]
		material_type: Literal["Aluminium", "uPVC", "Wood"]
		product_system: DF.Link | None
		description: DF.Data | None
		approx_quantity: DF.Int
		approx_area_sqm: DF.Float
		remarks: DF.SmallText | None
	# end: auto-generated types

	pass
