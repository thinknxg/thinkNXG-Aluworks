# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGQCTemplate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		template_name: DF.Data
		stage: Literal["Fabrication", "Final"]
		product_system: DF.Link | None
		disabled: DF.Check
		checks: DF.Table[NXGQCCheck]
	# end: auto-generated types

	pass
