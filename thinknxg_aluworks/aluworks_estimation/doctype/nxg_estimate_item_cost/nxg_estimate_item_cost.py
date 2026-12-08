# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateItemCost(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		section: DF.Data | None
		line_kind: Literal["Profile", "Finish", "Glass", "Hardware", "Accessory", "Other", "Fabrication", "Labour", "Installation", "Transport"] | None
		description: DF.Data | None
		unit_basis: DF.Data | None
		quantity: DF.Float
		rate: DF.Currency
		unit_amount: DF.Currency
		opening_quantity: DF.Int
		total_amount: DF.Currency
		priced: DF.Check
		note: DF.SmallText | None
	# end: auto-generated types

	pass
