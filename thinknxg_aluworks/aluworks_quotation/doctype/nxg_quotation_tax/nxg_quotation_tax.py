# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGQuotationTax(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		description: DF.Data | None
		charge_type: DF.Data | None
		rate: DF.Float
		amount: DF.Currency
		total: DF.Currency
	# end: auto-generated types

	pass
