# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.validators import settings_errors


class NXGAluworksSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		default_company: DF.Link | None
		display_length_unit: Literal["mm", "cm", "in"] | None
		default_costing_method: Literal["Standard Rate", "Last Purchase Rate", "Weighted Average"] | None
		default_wastage_aluminium: DF.Percent
		default_wastage_upvc: DF.Percent
		default_wastage_wood: DF.Percent
		default_kerf_mm: DF.Float
		default_end_trim_mm: DF.Float
		reusable_offcut_min_mm: DF.Float
		use_offcuts: DF.Check
		glass_sheet_width_mm: DF.Float
		glass_sheet_height_mm: DF.Float
		glass_edge_trim_mm: DF.Float
		glass_cut_gap_mm: DF.Float
		glass_allow_rotation: DF.Check
		require_fabrication_qc: DF.Check
		require_final_qc: DF.Check
		auto_issue_warranty: DF.Check
		service_item: DF.Link | None
		default_source_warehouse: DF.Link | None
		procurement_lead_days: DF.Int
		boq_purchase_approval_limit: DF.Currency
		auto_create_prospects: DF.Check
		quotation_validity_days: DF.Int
		max_discount_percent: DF.Percent
		min_margin_percent: DF.Percent
	# end: auto-generated types

	def validate(self):
		throw_if_errors(settings_errors(self.as_dict()))

	def get_wastage_percent(self, technology):
		"""Default wastage % for a material technology (used by estimation, Phase 4)."""
		return {
			"Aluminium": self.default_wastage_aluminium,
			"uPVC": self.default_wastage_upvc,
			"Wood": self.default_wastage_wood,
		}[technology]
