# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGRequirementItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		item: DF.Link | None
		item_name: DF.Data | None
		uom: DF.Link | None
		required_qty: DF.Float
		on_hand_qty: DF.Float
		other_reserved_qty: DF.Float
		incoming_qty: DF.Float
		reserved_qty: DF.Float
		shortage_qty: DF.Float
		requested_qty: DF.Float
		material_request: DF.Link | None
	# end: auto-generated types

	pass
