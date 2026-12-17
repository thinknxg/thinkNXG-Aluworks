# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

import json

from thinknxg_aluworks.workflows import events
from thinknxg_aluworks.calculators.pipeline import COMPONENT_KEYS
from thinknxg_aluworks.calculators.service import run_configuration
from thinknxg_aluworks.utils import extra_components
from thinknxg_aluworks.utils.elevation import elevation_svg
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGProductConfiguration(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		from_template: DF.Data | None
		project_opening: DF.Link
		version: DF.Int
		status: Literal["Draft", "Configured", "Approved", "Superseded"] | None
		enquiry: DF.Link | None
		company: DF.Link | None
		opening_ref: DF.Data | None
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
		total_components: DF.Int
		unresolved_count: DF.Int
		profile_length_m: DF.Float
		glass_area_sqm: DF.Float
		warnings: DF.SmallText | None
		geometry_json: DF.Code | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
	# end: auto-generated types

	LOCKED = ("Approved", "Superseded")

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status in self.LOCKED:
			frappe.throw(_("A {0} configuration is locked. Create a new version instead.").format(before.status.lower()))
		if events.is_state_change(self):
			return  # a workflow action only moves the state; the configuration is not calculated again
		self.apply_opening_defaults()
		result = run_configuration(self.engine_input())
		throw_if_errors(result["errors"], _("Configuration Error"))
		manual = self.manual_quantities()
		extras = extra_components.finish(extra_components.extra_rows(self.components))  # added by hand: kept as they are
		self.set("components", [])
		for comp in result["components"]:
			self.append("components", {k: comp.get(k) for k in COMPONENT_KEYS})
		dropped = self.apply_manual_quantities(manual)
		for extra in extras:
			self.append("components", {k: extra.get(k) for k in COMPONENT_KEYS + ("calc_qty", "qty_edited", "is_extra")})
		self.geometry_json = json.dumps(result["geometry"])
		self.update(extra_components.add_to_summary(result["summary"], extras))
		self.warnings = "\n".join(result["warnings"] + [_("Quantity typed for {0} no longer matches a component and was dropped").format(d) for d in dropped])
		self._derived_status = "Configured" if not result["unresolved"] else "Draft"
		if self.is_new():
			last = frappe.db.sql("select max(version) from `tabNXG Product Configuration` where project_opening = %s", self.project_opening)[0][0]
			self.version = (last or 0) + 1
		self.title = f"{self.opening_ref or self.project_opening} v{self.version}"
		for row in self.components:
			row.configuration_title = self.title

	@staticmethod
	def component_key(row):
		"""What identifies a component across calculations: where it is and what it is, not its size (so a resize keeps the typed quantity)."""
		return (row.element, row.panel_no, row.component_kind, row.profile_role, row.profile or row.hardware or row.item, row.description)

	def manual_quantities(self):
		"""{(component key, n): qty} for the rows whose Qty was typed in: it differs from the quantity calculated at the last save."""
		counts, manual = {}, {}
		for row in self.components:
			if row.is_extra:
				continue
			key = self.component_key(row)
			counts[key] = counts.get(key, 0) + 1
			if row.calc_qty is not None and abs((row.qty or 0) - (row.calc_qty or 0)) > 1e-6:
				if (row.qty or 0) < 0:
					frappe.throw(_("Row {0}: the quantity cannot be negative").format(row.idx))
				manual[(key, counts[key])] = row.qty
		return manual

	def apply_manual_quantities(self, manual):
		"""Remember the calculated quantity on every row, and put the typed quantities back. Returns the typed ones that matched nothing."""
		counts = {}
		for row in self.components:
			if row.is_extra:
				continue
			key = self.component_key(row)
			counts[key] = counts.get(key, 0) + 1
			row.calc_qty = row.qty
			typed = manual.pop((key, counts[key]), None)
			row.qty_edited = 0
			if typed is not None:
				row.qty, row.qty_edited = typed, 1
		return [f"{k[0][5] or k[0][2]} ({k[0][0]})" for k in manual]

	def onload(self):
		"""An open draft shows today's finish rates; an approved or superseded configuration keeps the rates it was approved with."""
		if self.status not in self.LOCKED and self.components:
			from thinknxg_aluworks.estimation.service import attach_finish_rates

			attach_finish_rates(self.components, self.as_dict())

	def print_elevation(self, max_px=360):
		"""SVG elevation for the print format, drawn from the stored geometry (empty when none)."""
		if not self.geometry_json:
			return ""
		return elevation_svg(json.loads(self.geometry_json), self.title or "", max_px=max_px)

	def engine_input(self):
		data = self.as_dict()
		data["divisions"] = [d.as_dict() for d in self.divisions]
		data["panel_overrides"] = [d.as_dict() for d in self.panel_overrides]
		return data

	def apply_opening_defaults(self):
		"""Blank size, system and series default to the measured opening."""
		if not self.project_opening:
			return
		opening = frappe.db.get_value(
			"NXG Project Opening", self.project_opening,
			["opening_ref", "width_mm", "height_mm", "product_system", "product_series", "status"], as_dict=True,
		)
		if not opening:
			return
		self.opening_ref = opening.opening_ref  # the title below always follows the opening's own number
		if opening.status != "Active" and self.is_new():
			frappe.throw(_("Opening {0} is {1}; configure an active opening").format(self.project_opening, opening.status))
		self.width_mm = self.width_mm or opening.width_mm
		self.height_mm = self.height_mm or opening.height_mm
		self.product_system = self.product_system or opening.product_system
		self.product_series = self.product_series or opening.product_series

	def on_update(self):
		events.set_derived(self, getattr(self, "_derived_status", None), ("Draft", "Configured"))

	def workflow_before(self, old, new):
		if new == "Approved":
			self.approved_by, self.approved_on = frappe.session.user, frappe.utils.now_datetime()

	def workflow_after(self, old, new):
		"""Approving a configuration supersedes the earlier approved version of the opening and makes this the opening's configuration."""
		if new != "Approved":
			return
		for name in frappe.get_all(
			"NXG Product Configuration",
			filters={"project_opening": self.project_opening, "status": "Approved", "name": ["!=", self.name]}, pluck="name",
		):
			frappe.db.set_value("NXG Product Configuration", name, "status", "Superseded")
		frappe.db.set_value(
			"NXG Project Opening", self.project_opening,
			{"active_configuration": self.name, "product_system": self.product_system, "product_series": self.product_series},
		)
