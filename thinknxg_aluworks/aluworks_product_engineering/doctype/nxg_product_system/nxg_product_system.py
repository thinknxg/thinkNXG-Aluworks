# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.engines import engine_key_for
from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.validators import product_system_errors


class NXGProductSystem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		system_name: DF.Data
		material_technology: Literal["Aluminium", "uPVC", "Wood"]
		engine_key: DF.Data | None
		product_category: Literal["Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"]
		operation_type: Literal["Sliding", "Casement", "Tilt and Turn", "Fixed", "Folding", "Lift and Slide", "French", "Panel", "Flush", "Multi-Track", "Combination", "Not Applicable"]
		brand: DF.Data | None
		supplier: DF.Link | None
		thermal_break: DF.Check
		default_wastage_percent: DF.Percent
		disabled: DF.Check
		description: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		throw_if_errors(product_system_errors(self.as_dict()))
		if self.material_technology:
			self.engine_key = engine_key_for(self.material_technology)
