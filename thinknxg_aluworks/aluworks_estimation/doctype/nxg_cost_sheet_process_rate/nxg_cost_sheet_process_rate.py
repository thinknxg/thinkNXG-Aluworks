# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGCostSheetProcessRate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		technology: Literal["All", "Aluminium", "uPVC", "Wood"]
		fabrication_per_sqm: DF.Currency
		fabrication_per_opening: DF.Currency
		installation_per_sqm: DF.Currency
		installation_per_opening: DF.Currency
		labour_per_sqm: DF.Currency
		labour_per_opening: DF.Currency
		transport_per_sqm: DF.Currency
		transport_per_opening: DF.Currency
		transport_per_quantity: DF.Currency
	# end: auto-generated types

	pass
