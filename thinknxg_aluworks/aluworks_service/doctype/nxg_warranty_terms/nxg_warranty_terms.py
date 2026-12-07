# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document



class NXGWarrantyTerms(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		terms_name: DF.Data
		product_system: DF.Link | None
		disabled: DF.Check
		frame_years: DF.Float
		glass_years: DF.Float
		hardware_years: DF.Float
		finish_years: DF.Float
		installation_years: DF.Float
		terms_text: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		years = [self.frame_years, self.glass_years, self.hardware_years, self.finish_years, self.installation_years]
		if not any((y or 0) > 0 for y in years):
			frappe.throw(_("Give at least one part some years of cover"))

	def on_trash(self):
		if frappe.db.exists("NXG Warranty", {"terms": self.name}):
			frappe.throw(_("Warranties use these terms. Disable them instead of deleting."))
