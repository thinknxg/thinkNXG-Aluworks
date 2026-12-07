# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGQCResultLine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		description: DF.Data | None
		check_type: DF.Data | None
		target_value: DF.Float
		tolerance: DF.Float
		unit: DF.Data | None
		mandatory: DF.Check
		measured_value: DF.Float
		result: Literal["Pass", "Fail"] | None
		remarks: DF.Data | None
	# end: auto-generated types

	pass
