# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class NXGEstimateMaterial(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		opening_series: DF.Data | None
		opening_ref: DF.Data | None
		configuration_title: DF.Data | None
		material_kind: Literal["Profile", "Finish", "Glass", "Hardware", "Accessory", "Other"] | None
		description: DF.Data | None
		profile: DF.Link | None
		hardware: DF.Link | None
		glass_specification: DF.Link | None
		item: DF.Link | None
		colour_finish: DF.Link | None
		finish_type: DF.Data | None
		finish_rate: DF.Currency
		finish_basis: DF.Data | None
		finish_rate_source: DF.SmallText | None
		unit_basis: DF.Data | None
		net_quantity: DF.Float
		wastage_percent: DF.Percent
		quantity: DF.Float
		gross_length_m: DF.Float
		rate: DF.Currency
		amount: DF.Currency
		priced: DF.Check
		note: DF.SmallText | None
	# end: auto-generated types

	pass
