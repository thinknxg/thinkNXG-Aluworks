# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateOpeningRate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		opening_series: DF.Data | None
		labour_quantity: DF.Float
		labour_per_opening: DF.Currency
		labour_rate: DF.Currency
		transport_quantity: DF.Float
		transport_per_opening: DF.Currency
		transport_amount: DF.Currency
		individual: DF.Check
	# end: auto-generated types

	pass
