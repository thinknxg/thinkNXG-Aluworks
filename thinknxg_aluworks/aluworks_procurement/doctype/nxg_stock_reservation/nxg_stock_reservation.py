# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGStockReservation(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		requirement: DF.Link
		company: DF.Link | None
		requirement_line: DF.Data | None
		sales_order: DF.Link | None
		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		item: DF.Link | None
		uom: DF.Link | None
		quantity: DF.Float
		warehouse: DF.Link | None
		status: Literal["Active", "Released", "Consumed"] | None
	# end: auto-generated types

	pass
