# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateOpening(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		project_opening: DF.Link | None
		opening_series: DF.Data | None
		opening_ref: DF.Data | None
		location: DF.Data | None
		description: DF.SmallText | None
		section: DF.Data | None
		configuration: DF.Link | None
		elevation_diagram: DF.Data | None
		technology: DF.Data | None
		width_mm: DF.Float
		height_mm: DF.Float
		area_sqm: DF.Float
		quantity: DF.Int
		unit_material: DF.Currency
		unit_fabrication: DF.Currency
		unit_labour: DF.Currency
		unit_installation: DF.Currency
		unit_transport: DF.Currency
		unit_contingency: DF.Currency
		unit_overhead: DF.Currency
		unit_cost: DF.Currency
		unit_margin: DF.Currency
		unit_selling: DF.Currency
		total_cost: DF.Currency
		total_selling: DF.Currency
		unpriced_count: DF.Int
		remarks: DF.SmallText | None
	# end: auto-generated types

	pass
