# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBOQRevisionItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		boq_row: DF.Data | None
		item_code: DF.Link
		item_name: DF.Data | None
		uom: DF.Link | None
		warehouse: DF.Link | None
		change_type: Literal["Unchanged", "Added", "Modified", "Removed"] | None
		remove: DF.Check
		old_qty: DF.Float
		new_qty: DF.Float
		old_rate: DF.Currency
		new_rate: DF.Currency
		old_amount: DF.Currency
		new_amount: DF.Currency
		qty_variance: DF.Float
		rate_variance: DF.Currency
		amount_variance: DF.Currency
		requested_qty: DF.Float
		remarks: DF.SmallText | None
	# end: auto-generated types

	pass
