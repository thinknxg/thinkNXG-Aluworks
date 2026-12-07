# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt, getdate, now_datetime

from thinknxg_aluworks.estimation import service
from thinknxg_aluworks.utils.errors import throw_if_errors


class NXGEstimate(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		enquiry: DF.Link
		version: DF.Int
		status: Literal["Draft", "Costed", "Approved", "Superseded"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		estimate_date: DF.Date
		cost_sheet: DF.Link
		cost_sheet_currency: DF.Link | None
		currency: DF.Link | None
		conversion_rate: DF.Float
		overhead_percent: DF.Percent
		margin_percent: DF.Percent
		items: DF.Table[NXGEstimateOpening]
		materials: DF.Table[NXGEstimateMaterial]
		total_openings: DF.Int
		total_units: DF.Int
		unpriced_count: DF.Int
		total_material: DF.Currency
		total_fabrication: DF.Currency
		total_installation: DF.Currency
		total_overhead: DF.Currency
		total_cost: DF.Currency
		total_margin: DF.Currency
		total_selling: DF.Currency
		margin_of_selling_percent: DF.Percent
		warnings: DF.SmallText | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		notes: DF.SmallText | None
	# end: auto-generated types

	LOCKED = ("Approved", "Superseded")
	TOTAL_KEYS = (
		"total_openings", "total_units", "unpriced_count", "total_material", "total_fabrication", "total_installation",
		"total_overhead", "total_cost", "total_margin", "total_selling", "margin_of_selling_percent",
	)
	ITEM_KEYS = (
		"project_opening", "opening_ref", "location", "configuration", "technology", "width_mm", "height_mm", "area_sqm", "quantity",
		"unit_material", "unit_fabrication", "unit_installation", "unit_overhead", "unit_cost", "unit_margin", "unit_selling",
		"total_cost", "total_selling", "unpriced_count", "remarks",
	)
	MATERIAL_KEYS = (
		"material_kind", "description", "profile", "hardware", "glass_specification", "item", "colour_finish", "unit_basis", "net_quantity",
		"wastage_percent", "quantity", "gross_length_m", "rate", "amount", "priced", "note",
	)

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status in self.LOCKED:
			frappe.throw(_("A {0} estimate is locked. Create a new version instead.").format(before.status.lower()))
		self.check_enquiry()
		self.check_cost_sheet()
		self.apply_sheet_defaults(before)
		self.apply_conversion_rate(before)
		if self.is_new():
			last = frappe.db.sql("select max(version) from `tabNXG Estimate` where enquiry = %s", self.enquiry)[0][0]
			self.version = (last or 0) + 1
		self.title = f"{self.enquiry} v{self.version}"
		self.recalculate()

	def check_enquiry(self):
		enquiry = frappe.db.get_value("NXG Enquiry", self.enquiry, ["status", "company", "customer_name", "project_name"], as_dict=True)
		if not enquiry:
			frappe.throw(_("Enquiry {0} was not found").format(self.enquiry))
		if enquiry.status == "Lost" and self.is_new():
			frappe.throw(_("Enquiry {0} is Lost; reopen it before estimating").format(self.enquiry))
		# set here, not left to fetch_from, because validate runs before fetched values are filled in
		self.company, self.customer_name, self.project_name = enquiry.company, enquiry.customer_name, enquiry.project_name

	def check_cost_sheet(self):
		sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, ["docstatus", "company", "currency", "valid_from"], as_dict=True)
		if not sheet:
			frappe.throw(_("Cost Sheet {0} was not found").format(self.cost_sheet))
		if sheet.docstatus != 1:
			frappe.throw(_("Cost Sheet {0} must be submitted before it is used for an estimate").format(self.cost_sheet))
		if sheet.company != self.company:
			frappe.throw(_("Cost Sheet {0} is for {1}, but the enquiry belongs to {2}").format(self.cost_sheet, sheet.company, self.company))
		if getdate(sheet.valid_from) > getdate(self.estimate_date):
			frappe.throw(_("Cost Sheet {0} is valid from {1}, after the estimate date {2}").format(self.cost_sheet, sheet.valid_from, self.estimate_date))
		self.cost_sheet_currency = sheet.currency
		self.currency = frappe.get_cached_value("Company", self.company, "default_currency")

	def apply_sheet_defaults(self, before):
		"""Overhead and margin follow the cost sheet until the user edits them on this estimate."""
		if before and before.cost_sheet == self.cost_sheet:
			return
		sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, ["overhead_percent", "margin_percent"], as_dict=True)
		for key in ("overhead_percent", "margin_percent"):
			edited = before is not None and flt(self.get(key)) != flt(before.get(key))
			if not edited and (before is not None or self.get(key) is None):
				self.set(key, sheet[key])

	def apply_conversion_rate(self, before):
		moved = before is None or before.cost_sheet != self.cost_sheet or getdate(before.estimate_date) != getdate(self.estimate_date)
		typed = before is not None and flt(before.conversion_rate) != flt(self.conversion_rate)
		rate = flt(self.conversion_rate)
		if self.cost_sheet_currency == self.currency:
			self.conversion_rate = 1
		elif not rate or (before is None and rate == 1) or (before is not None and moved and not typed):
			self.conversion_rate = service.exchange_rate(self.cost_sheet_currency, self.currency, self.estimate_date)
		if flt(self.conversion_rate) <= 0:
			frappe.throw(
				_("No exchange rate from {0} to {1} on {2}. Add a Currency Exchange record or enter the conversion rate.").format(
					self.cost_sheet_currency, self.currency, self.estimate_date
				)
			)

	def recalculate(self):
		result = service.calculate(self.enquiry, self.cost_sheet, self.conversion_rate, self.overhead_percent, self.margin_percent)
		throw_if_errors(result["errors"], _("Estimate Error"))
		self.set("items", [])
		for row in result["items"]:
			self.append("items", {k: row.get(k) for k in self.ITEM_KEYS})
		self.set("materials", [])
		for row in result["materials"]:
			self.append("materials", {k: row.get(k) for k in self.MATERIAL_KEYS})
		for key in self.TOTAL_KEYS:
			self.set(key, result["totals"][key])
		self.warnings = "\n".join(result["warnings"])
		self.status = "Costed" if not result["unpriced_count"] else "Draft"

	def stale_reason(self):
		"""Why an estimate no longer matches the project, or None."""
		now = service.configuration_snapshot(self.enquiry)
		used = {row.project_opening: row.configuration for row in self.items}
		if now != used:
			return _("The openings or their approved configurations changed after this estimate was calculated. Save the estimate to recalculate it.")
		return None

	def approve(self):
		if self.status != "Costed":
			frappe.throw(_("Only a Costed estimate (every line priced) can be approved"))
		sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, "docstatus")
		if sheet != 1:
			frappe.throw(_("Cost Sheet {0} is no longer submitted").format(self.cost_sheet))
		reason = self.stale_reason()
		if reason:
			frappe.throw(reason)
		for name in frappe.get_all("NXG Estimate", filters={"enquiry": self.enquiry, "status": "Approved", "name": ["!=", self.name]}, pluck="name"):
			frappe.db.set_value("NXG Estimate", name, "status", "Superseded")
		self.db_set({"status": "Approved", "approved_by": frappe.session.user, "approved_on": now_datetime()})
		frappe.db.set_value("NXG Enquiry", self.enquiry, "active_estimate", self.name)
