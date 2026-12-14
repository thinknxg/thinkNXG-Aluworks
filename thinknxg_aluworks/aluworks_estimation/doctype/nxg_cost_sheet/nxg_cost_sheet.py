# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.estimation.costing import cost_sheet_errors
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGCostSheet(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		sheet_name: DF.Data
		company: DF.Link
		currency: DF.Link
		valid_from: DF.Date
		overhead_percent: DF.Percent
		contingency_percent: DF.Percent
		margin_percent: DF.Percent
		glass_wastage_percent: DF.Percent
		rates: DF.Table[NXGCostSheetRate]
		finish_rates: DF.Table[NXGCostSheetFinishRate]
		process_rates: DF.Table[NXGCostSheetProcessRate]
		notes: DF.SmallText | None
		amended_from: DF.Link | None
	# end: auto-generated types

	def validate(self):
		throw_if_errors(cost_sheet_errors(self.as_dict()), _("Cost Sheet Error"))
		self.fill_descriptions()

	def fill_descriptions(self):
		for row in self.rates:
			if row.rate_for == "Profile" and row.profile:
				row.rate_description = frappe.db.get_value("NXG Profile Master", row.profile, "profile_code")
			elif row.rate_for == "Hardware" and row.hardware:
				row.rate_description = frappe.db.get_value("NXG Hardware Master", row.hardware, "hardware_code")
			elif row.rate_for == "Glass" and row.glass_specification:
				row.rate_description = row.glass_specification
			elif row.rate_for == "Profile Technology" and row.technology:
				row.rate_description = f"All {row.technology} profiles"
			elif row.rate_for == "Accessory" and row.item:
				row.rate_description = frappe.db.get_value("Item", row.item, "item_name")

	def before_submit(self):
		if not self.rates:
			frappe.throw(_("Add at least one material rate before submitting"))
		clash = frappe.db.get_value(
			"NXG Cost Sheet",
			{"company": self.company, "currency": self.currency, "valid_from": self.valid_from, "docstatus": 1, "name": ["!=", self.name]},
		)
		if clash:
			frappe.throw(_("{0} already covers {1} in {2} from {3}. Change the valid-from date or cancel it.").format(clash, self.company, self.currency, self.valid_from))
