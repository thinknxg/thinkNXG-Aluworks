# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGProductionOpening(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_ref: DF.Data | None
		location: DF.Data | None
		quantity: DF.Int
		configuration: DF.Link | None
		stage: Literal["Pending", "Cutting", "Fabrication", "Glazing", "Ready"] | None
		stage_on: DF.Datetime | None
		stage_by: DF.Link | None
		finished_item: DF.Link | None
		finished_entry: DF.Link | None
	# end: auto-generated types

	pass
