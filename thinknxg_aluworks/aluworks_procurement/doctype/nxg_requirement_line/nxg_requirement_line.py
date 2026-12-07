# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGRequirementLine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		location: DF.Data | None
		material_kind: DF.Data | None
		description: DF.Data | None
		profile: DF.Link | None
		hardware: DF.Link | None
		glass_specification: DF.Link | None
		item: DF.Link | None
		uom: DF.Link | None
		basis_quantity: DF.Float
		basis_unit: DF.Data | None
		quantity: DF.Float
		reserved_qty: DF.Float
		status: Literal["Stock", "Service", "No Item", "Problem", "Skipped"] | None
		note: DF.SmallText | None
	# end: auto-generated types

	pass
