# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.aluworks_configurator.doctype.nxg_product_configuration.nxg_product_configuration import NXGProductConfiguration
from thinknxg_aluworks.calculators.pipeline import COMPONENT_KEYS
from thinknxg_aluworks.calculators.service import run_configuration
from thinknxg_aluworks.utils import extra_components
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGConfigurationTemplate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		template_name: DF.Data
		disabled: DF.Check
		company: DF.Link | None
		material_technology: DF.Data | None
		description: DF.SmallText | None
		product_system: DF.Link
		product_series: DF.Link
		layout_template: DF.Link
		colour_finish: DF.Link | None
		glass_specification: DF.Link | None
		width_mm: DF.Float
		height_mm: DF.Float
		divisions: DF.Table[NXGConfigurationDivision]
		panel_overrides: DF.Table[NXGConfigurationPanel]
		components: DF.Table[NXGConfigurationComponent]
		source_configuration: DF.Data | None
		saved_by: DF.Link | None
		saved_on: DF.Datetime | None
	# end: auto-generated types

	# the same typed-quantity rules as a product configuration: a quantity typed in the Components table is kept when the structure is recalculated
	component_key = staticmethod(NXGProductConfiguration.component_key)
	manual_quantities = NXGProductConfiguration.manual_quantities
	apply_manual_quantities = NXGProductConfiguration.apply_manual_quantities

	def validate(self):
		"""A template is always a configuration that works: the engine runs on save and the component structure is stored with it.
		Quantities typed in by the user stay; every other quantity follows the calculation."""
		data = self.as_dict()
		data["divisions"] = [d.as_dict() for d in self.divisions]
		manual = self.manual_quantities()
		extras = extra_components.finish(extra_components.extra_rows(self.components))  # added by hand: kept as they are
		result = run_configuration(data)
		throw_if_errors(result["errors"], _("Template Error"))
		self.set("components", [])
		for comp in result["components"]:
			self.append("components", {k: comp.get(k) for k in COMPONENT_KEYS})
		lost = self.apply_manual_quantities(manual)
		for extra in extras:
			self.append("components", {k: extra.get(k) for k in COMPONENT_KEYS + ("calc_qty", "qty_edited", "is_extra")})
		if lost:
			frappe.msgprint(_("These quantities were not kept because the component no longer exists: {0}").format(", ".join(lost)), indicator="orange")
		self.saved_by = frappe.session.user
		self.saved_on = frappe.utils.now_datetime()
