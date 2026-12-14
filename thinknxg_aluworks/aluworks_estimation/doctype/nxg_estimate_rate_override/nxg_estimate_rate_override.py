# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateRateOverride(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		rate_for: Literal["Profile", "Hardware", "Glass", "Accessory", "Profile Technology"]
		profile: DF.Link | None
		hardware: DF.Link | None
		glass_specification: DF.Link | None
		item: DF.Link | None
		technology: Literal["Aluminium", "uPVC", "Wood"] | None
		rate_basis: Literal["Per Metre", "Per Kg", "Per m2", "Each"] | None
		sheet_rate: DF.Currency
		rate: DF.Currency
		reason: DF.Data | None
	# end: auto-generated types

	pass
