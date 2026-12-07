# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGQuotationItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		location: DF.Data | None
		configuration: DF.Link | None
		description: DF.SmallText | None
		width_mm: DF.Float
		height_mm: DF.Float
		quantity: DF.Int
		list_rate: DF.Currency
		discount_percent: DF.Percent
		net_rate: DF.Currency
		amount: DF.Currency
		net_after_discount: DF.Currency
		vat_amount: DF.Currency
		rate_with_vat: DF.Currency
		amount_with_vat: DF.Currency
		unit_cost: DF.Currency
		line_margin_percent: DF.Percent
	# end: auto-generated types

	pass
