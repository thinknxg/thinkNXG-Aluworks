# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEnquiryFollowUp(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		follow_up_date: DF.Date
		mode: Literal["Call", "Email", "WhatsApp", "Site Visit", "Meeting", "Other"]
		spoken_with: DF.Data | None
		notes: DF.SmallText
		next_follow_up_date: DF.Date | None
		done_by: DF.Link | None
	# end: auto-generated types

	pass
