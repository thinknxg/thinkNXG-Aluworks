# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBOQItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		item_code: DF.Link
		item_name: DF.Data | None
		description: DF.SmallText | None
		item_group: DF.Link | None
		uom: DF.Link
		source_type: Literal["Material Requirement", "Manual Addition", "Mixed"] | None
		required_qty: DF.Float
		available_stock: DF.Float
		allocated_qty: DF.Float
		shortage_qty: DF.Float
		additional_qty: DF.Float
		boq_qty: DF.Float
		rate: DF.Currency
		rate_source: Literal["Last Purchase Rate", "Valuation Rate", "Item Price", "Cost Sheet", "Manual"] | None
		amount: DF.Currency
		warehouse: DF.Link | None
		required_date: DF.Date | None
		remarks: DF.SmallText | None
		requested_qty: DF.Float
		ordered_qty: DF.Float
		received_qty: DF.Float
		pending_qty: DF.Float
		procurement_status: Literal["Not Requested", "Requested", "Ordered", "Partially Received", "Received"] | None
		last_material_request: DF.Link | None
		revision_request: DF.Link | None
		project_revision: DF.Link | None
	# end: auto-generated types

	pass
