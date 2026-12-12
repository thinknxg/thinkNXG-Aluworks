# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGBOQSource(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		item_code: DF.Link | None
		warehouse: DF.Link | None
		requirement: DF.Link | None
		requirement_item: DF.Data | None
		required_qty: DF.Float
		shortage_qty: DF.Float
		requested_qty: DF.Float
		fetched_qty: DF.Float
		fetched_on: DF.Datetime | None
	# end: auto-generated types

	pass
