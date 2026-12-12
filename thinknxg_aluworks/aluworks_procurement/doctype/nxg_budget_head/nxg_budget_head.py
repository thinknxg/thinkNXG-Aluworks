# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBudgetHead(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		head_name: DF.Data
		category: Literal["Materials", "Labour", "Subcontract", "Installation", "Transport", "Overheads", "Other"]
		expense_account: DF.Link | None
		disabled: DF.Check
		description: DF.SmallText | None
	# end: auto-generated types

	pass
