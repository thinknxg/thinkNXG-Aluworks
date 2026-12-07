# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.tax import rules


class NXGTaxProfile(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		company: DF.Link
		country: DF.Link
		vat_rate: DF.Percent
		einvoice_scheme: Literal["None", "UAE PINT AE", "Oman Fawtara", "KSA ZATCA", "Bahrain", "Other"] | None
		sales_template: DF.Link | None
		zero_rated_template: DF.Link | None
		exempt_template: DF.Link | None
		purchase_template: DF.Link | None
		output_account: DF.Link | None
		input_account: DF.Link | None
	# end: auto-generated types

	def validate(self):
		problem = rules.rate_problem(self.vat_rate)
		if problem:
			frappe.throw(problem)
