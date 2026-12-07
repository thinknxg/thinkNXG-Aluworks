# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGServiceVisit(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		visit_date: DF.Date
		technician: DF.Data | None
		work_done: DF.SmallText | None
		parts_used: DF.SmallText | None
		hours: DF.Float
	# end: auto-generated types

	pass
