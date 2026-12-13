# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBudgetRevisionLine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		budget_line: DF.Data | None
		budget_head: DF.Link
		description: DF.Data | None
		category: DF.Data | None
		current_amount: DF.Currency
		revised_amount: DF.Currency
		change_amount: DF.Currency
		change_percent: DF.Percent
		committed_amount: DF.Currency
		actual_amount: DF.Currency
		change_type: Literal["Unchanged", "Added", "Increased", "Decreased"] | None
		remarks: DF.Data | None
	# end: auto-generated types

	pass
