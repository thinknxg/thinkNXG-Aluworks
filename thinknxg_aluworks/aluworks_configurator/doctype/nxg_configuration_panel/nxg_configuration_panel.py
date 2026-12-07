# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGConfigurationPanel(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		row_no: DF.Int
		col_no: DF.Int
		panel_type: Literal["Fixed", "Sliding Left", "Sliding Right", "Casement Left", "Casement Right", "Tilt and Turn Left", "Tilt and Turn Right", "Top Hung", "Door Leaf Left", "Door Leaf Right", "Louver"]
	# end: auto-generated types

	pass
