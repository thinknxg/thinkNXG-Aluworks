# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBudgetRevision(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		revision_no: DF.Int
		revised_by: DF.Link | None
		revised_on: DF.Datetime | None
		reason: DF.SmallText | None
		total_before: DF.Currency
		revision_request: DF.Link | None
	# end: auto-generated types

	pass
