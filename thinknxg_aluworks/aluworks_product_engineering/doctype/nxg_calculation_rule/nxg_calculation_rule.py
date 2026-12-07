# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.calculators.rules import rule_errors
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGCalculationRule(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		rule_name: DF.Data
		product_system: DF.Link
		product_series: DF.Link | None
		applies_to: Literal["Frame", "Vertical Mullion", "Horizontal Transom", "Any Panel", "Fixed", "Sliding Left", "Sliding Right", "Casement Left", "Casement Right", "Tilt and Turn Left", "Tilt and Turn Right", "Top Hung", "Door Leaf Left", "Door Leaf Right", "Louver"]
		disabled: DF.Check
		constants: DF.Table[NXGCalculationRuleConstant]
		lines: DF.Table[NXGCalculationRuleLine]
		description: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		throw_if_errors(rule_errors(self.as_dict()))
		if self.product_series:
			system = frappe.db.get_value("NXG Product Series", self.product_series, "product_system")
			if system != self.product_system:
				frappe.throw(_("Series {0} belongs to {1}, not {2}").format(self.product_series, system, self.product_system))
		if not self.disabled:
			filters = {
				"product_system": self.product_system, "product_series": self.product_series or ["is", "not set"],
				"applies_to": self.applies_to, "disabled": 0, "name": ["!=", self.name or ""],
			}
			duplicate = frappe.db.get_value("NXG Calculation Rule", filters)
			if duplicate:
				frappe.throw(
					_("An active rule for {0} / {1} / {2} already exists ({3})").format(
						self.product_system, self.product_series or _("all series"), self.applies_to, duplicate
					),
					frappe.DuplicateEntryError,
				)
