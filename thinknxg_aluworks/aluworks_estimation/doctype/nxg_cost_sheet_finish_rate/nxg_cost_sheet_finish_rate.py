# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCostSheetFinishRate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		colour_finish: DF.Link
		rate_basis: Literal["Per Kg", "Per Metre"]
		rate: DF.Currency
	# end: auto-generated types

	pass
