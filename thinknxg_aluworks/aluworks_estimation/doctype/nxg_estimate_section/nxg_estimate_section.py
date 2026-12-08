# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateSection(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		section: DF.Data | None
		openings: DF.Int
		units: DF.Int
		area_sqm: DF.Float
		total_material: DF.Currency
		total_fabrication: DF.Currency
		total_labour: DF.Currency
		total_installation: DF.Currency
		total_transport: DF.Currency
		total_contingency: DF.Currency
		total_overhead: DF.Currency
		total_cost: DF.Currency
		total_margin: DF.Currency
		total_selling: DF.Currency
	# end: auto-generated types

	pass
