# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBudgetLine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		budget_head: DF.Link
		category: DF.Data | None
		description: DF.Data | None
		source: Literal["Manual", "BOQ", "Estimate"] | None
		budget_amount: DF.Currency
		committed_amount: DF.Currency
		actual_amount: DF.Currency
		balance_amount: DF.Currency
		percent_used: DF.Percent
		remarks: DF.SmallText | None
	# end: auto-generated types

	pass
