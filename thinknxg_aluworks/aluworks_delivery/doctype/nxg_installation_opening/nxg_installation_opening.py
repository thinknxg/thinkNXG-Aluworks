# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGInstallationOpening(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link
		opening_ref: DF.Data | None
		location: DF.Data | None
		quantity: DF.Int
		status: Literal["Pending", "In Progress", "Installed"] | None
		installed_on: DF.Datetime | None
	# end: auto-generated types

	pass
