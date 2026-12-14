# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

import json

from frappe.utils import cint, flt, getdate, now_datetime

from thinknxg_aluworks.estimation import service
from thinknxg_aluworks.estimation.costing import apply_shared_opening_rates, sync_opening_rate_rows
from thinknxg_aluworks.utils.elevation import elevation_svg
from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.workflows import events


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
		status: Literal["Draft", "Costed", "Submitted", "Approved", "Rejected", "Superseded"] | None
		revision_of: DF.Link | None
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
		contingency_percent: DF.Percent
		contingency_amount: DF.Currency
		tax_percent: DF.Percent
		rate_overrides: DF.Table[NXGEstimateRateOverride]
		labour_quantity: DF.Float
		labour_per_opening: DF.Currency
		labour_rate: DF.Currency
		transport_quantity: DF.Float
		transport_per_opening: DF.Currency
		transport_rate: DF.Currency
		opening_rates: DF.Table[NXGEstimateOpeningRate]
		sections: DF.Table[NXGEstimateSection]
		items: DF.Table[NXGEstimateOpening]
		item_costs: DF.Table[NXGEstimateItemCost]
		materials: DF.Table[NXGEstimateMaterial]
		total_openings: DF.Int
		total_units: DF.Int
		unpriced_count: DF.Int
		total_material: DF.Currency
		total_fabrication: DF.Currency
		total_installation: DF.Currency
		total_labour: DF.Currency
		total_transport: DF.Currency
		total_contingency: DF.Currency
		total_overhead: DF.Currency
		total_cost: DF.Currency
		total_margin: DF.Currency
		total_selling: DF.Currency
		total_tax: DF.Currency
		grand_total: DF.Currency
		margin_of_selling_percent: DF.Percent
		warnings: DF.SmallText | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		submitted_by: DF.Link | None
		submitted_on: DF.Datetime | None
		rejected_by: DF.Link | None
		rejected_on: DF.Datetime | None
		rejection_reason: DF.SmallText | None
		notes: DF.SmallText | None
		revision_reason: DF.SmallText | None
		inputs_snapshot: DF.LongText | None
	# end: auto-generated types

	LOCKED = ("Submitted", "Approved", "Rejected", "Superseded")
	TRACKING = ("approved_by", "approved_on", "submitted_by", "submitted_on", "rejected_by", "rejected_on", "rejection_reason")

	def onload(self):
		"""Elevation drawings of the configurations the openings use, drawn from the stored geometry so panel numbers and
		opening directions are exactly those of the configuration. Sent once per configuration, not per row."""
		drawings = {}
		for name in {row.configuration for row in self.items if row.configuration}:
			if not frappe.has_permission("NXG Product Configuration", "read", name):
				continue
			geometry, title = frappe.db.get_value("NXG Product Configuration", name, ["geometry_json", "title"]) or (None, None)
			if geometry:
				drawings[name] = elevation_svg(json.loads(geometry), title or name, max_px=320)
		self.set_onload("elevations", drawings)

	TOTAL_KEYS = (
		"total_openings", "total_units", "unpriced_count", "total_material", "total_fabrication", "total_labour", "total_installation",
		"total_transport", "total_contingency", "total_overhead", "total_cost", "total_margin", "total_selling", "margin_of_selling_percent",
		"total_tax", "grand_total",
	)
	ITEM_KEYS = (
		"project_opening", "opening_ref", "opening_series", "location", "section", "configuration", "technology", "width_mm", "height_mm", "area_sqm", "quantity",
		"unit_material", "unit_fabrication", "unit_labour", "unit_installation", "unit_transport", "unit_contingency", "unit_overhead",
		"unit_cost", "unit_margin", "unit_selling", "total_cost", "total_selling", "unpriced_count", "remarks", "description",
	)
	SECTION_KEYS = (
		"section", "openings", "units", "area_sqm", "total_material", "total_fabrication", "total_labour", "total_installation", "total_transport",
		"total_contingency", "total_overhead", "total_cost", "total_margin", "total_selling",
	)
	COST_KEYS = (
		"project_opening", "opening_ref", "section", "line_kind", "description", "unit_basis", "quantity", "rate", "unit_amount",
		"opening_quantity", "total_amount", "priced", "note",
	)
	MATERIAL_KEYS = (
		"material_kind", "description", "opening_ref", "opening_series", "configuration_title", "profile", "hardware", "glass_specification", "item", "colour_finish", "finish_type", "finish_rate", "finish_basis", "finish_rate_source",
		"unit_basis", "net_quantity", "wastage_percent", "quantity", "gross_length_m", "rate", "amount", "priced", "note",
	)

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status in self.LOCKED:
			if not events.only_changed(self, self.TRACKING):
				frappe.throw(_("A {0} estimate is locked. Create a new version instead.").format(before.status.lower()))
			return  # only the approval tracking or the state changed: nothing to calculate again
		if events.is_state_change(self):
			return  # a workflow action only moves the state; the estimate is not calculated again
		self.check_enquiry()
		self.check_cost_sheet()
		self.apply_sheet_defaults(before)
		self.check_project_rate_permission(before)
		self.apply_project_rate_defaults(before)
		self.sync_opening_rates(before)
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
		"""Overhead, margin and contingency follow the cost sheet until the user edits them on this estimate."""
		if before and before.cost_sheet == self.cost_sheet:
			return
		sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, ["overhead_percent", "margin_percent", "contingency_percent"], as_dict=True)
		for key in ("overhead_percent", "margin_percent", "contingency_percent"):
			edited = before is not None and flt(self.get(key)) != flt(before.get(key))
			if not edited and (before is not None or self.get(key) is None):
				self.set(key, sheet[key])

	PROJECT_RATE_FIELDS = ("labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening")

	def apply_project_rate_defaults(self, before):
		"""Labour per Opening and Transport per Opening start from the cost sheet and stay as the user sets them for this project."""
		if before and before.cost_sheet == self.cost_sheet and (self.labour_per_opening is not None or self.transport_per_opening is not None):
			return
		defaults = service.default_project_rates(self.enquiry, self.cost_sheet)
		for key in ("labour_per_opening", "transport_per_opening"):
			edited = before is not None and flt(self.get(key)) != flt(before.get(key))
			if not edited:
				self.set(key, defaults[key])

	OPENING_RATE_KEYS = (
		"project_opening", "opening_ref", "opening_series", "labour_quantity", "labour_per_opening", "labour_rate",
		"transport_quantity", "transport_per_opening", "transport_amount", "individual",
	)

	def sync_opening_rates(self, before):
		"""One Opening Rates row for every opening. Rates start from the cost sheet (never written back to it), stay as the user set them, and
		Labour Rate / Transport Amount are always quantity x rate."""
		defaults, shared_default = service.opening_rate_context(self.enquiry, self.cost_sheet)
		rows = sync_opening_rate_rows(
			defaults, [r.as_dict() for r in self.opening_rates],
			{k: flt(self.get(k)) for k in ("labour_per_opening", "transport_per_opening")}, shared_default,
			shared_before=before and {k: flt(before.get(k)) for k in ("labour_per_opening", "transport_per_opening")},
			before_rows=before and [r.as_dict() for r in before.opening_rates],
			sheet_changed=before is not None and before.cost_sheet != self.cost_sheet,
			bulk=bool(self.flags.get("bulk_opening_rates")),
		)
		self.set("opening_rates", [])
		for row in rows:
			self.append("opening_rates", {k: row.get(k) for k in self.OPENING_RATE_KEYS})

	@frappe.whitelist()
	def apply_shared_rates(self, scope="All Openings", opening_series=None, openings=None, labour_quantity=None, labour_per_opening=None,
						   transport_quantity=None, transport_per_opening=None, overwrite=0):
		"""Apply the same quantity and rates to all openings, one series or selected openings, and save. Openings whose rates were typed for
		them (individual) keep them unless `overwrite`."""
		self.check_permission("write")
		if self.is_new():
			frappe.throw(_("Save the estimate first; its openings are listed when it is saved"))
		if self.status in self.LOCKED:
			frappe.throw(_("A {0} estimate is locked. Create a new version instead.").format(self.status.lower()))
		if not set(frappe.get_roles()) & {"Costing Manager", "thinkNXG Administrator", "System Manager"}:
			frappe.throw(_("Only a Costing Manager can change the rates of a project"))
		if isinstance(openings, str):
			openings = json.loads(openings or "[]")
		values = {"labour_quantity": labour_quantity, "labour_per_opening": labour_per_opening,
				  "transport_quantity": transport_quantity, "transport_per_opening": transport_per_opening}
		try:
			rows, applied, skipped = apply_shared_opening_rates(
				[r.as_dict() for r in self.opening_rates], scope, values, series=opening_series, openings=openings, overwrite=cint(overwrite))
		except ValueError as e:
			frappe.throw(_(str(e)))
		self.set("opening_rates", [])
		for row in rows:
			self.append("opening_rates", {k: row.get(k) for k in self.OPENING_RATE_KEYS})
		self.flags.bulk_opening_rates = True
		try:
			self.save()
		finally:
			self.flags.bulk_opening_rates = False
		return {"applied": applied, "skipped": skipped}

	def project_rates_snapshot(self, doc):
		rows = lambda table, keys: [tuple(flt(r.get(k)) if isinstance(r.get(k), (int, float)) else r.get(k) for k in keys) for r in doc.get(table)]
		return (
			[flt(doc.get(k)) for k in self.PROJECT_RATE_FIELDS],
			rows("rate_overrides", ("rate_for", "profile", "hardware", "glass_specification", "item", "technology", "rate_basis", "rate")),
			rows("opening_rates", ("project_opening", "opening_series", "labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening")),
		)

	def check_project_rate_permission(self, before):
		"""Only a Costing Manager (or an administrator) changes the rates of a project; the cost sheet stays as it is."""
		if before is None:
			typed_rows = [r for r in self.opening_rates if not r.project_opening or r.individual or flt(r.labour_quantity) or flt(r.transport_quantity)]
			changed = bool(self.rate_overrides or typed_rows or flt(self.labour_quantity) or flt(self.transport_quantity))
		else:
			changed = self.project_rates_snapshot(before) != self.project_rates_snapshot(self)
		if changed and not set(frappe.get_roles()) & {"Costing Manager", "thinkNXG Administrator", "System Manager"}:
			frappe.throw(_("Only a Costing Manager can change the rates of a project"))
		for row in self.rate_overrides:
			row.sheet_rate = service.sheet_rate(self.cost_sheet, row.as_dict())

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
		self.tax_percent = service.tax_percent_for(self.company)
		result = service.calculate(
			self.enquiry, self.cost_sheet, self.conversion_rate, self.overhead_percent, self.margin_percent, self.contingency_percent, self.tax_percent,
			project={
				"rate_overrides": [r.as_dict() for r in self.rate_overrides], "opening_rates": [r.as_dict() for r in self.opening_rates],
				"labour": {"quantity": flt(self.labour_quantity), "rate": flt(self.labour_per_opening)},
				"transport": {"quantity": flt(self.transport_quantity), "rate": flt(self.transport_per_opening)},
				"contingency_amount": flt(self.contingency_amount),
			},
		)
		throw_if_errors(result["errors"], _("Estimate Error"))
		typed = {r.project_opening: r.description for r in self.items if r.description}  # entered by the user, so kept
		self.set("items", [])
		for row in result["items"]:
			self.append("items", {k: row.get(k) for k in self.ITEM_KEYS} | {"description": typed.get(row.get("project_opening"))})
		self.set("sections", [])
		for row in result["sections"]:
			self.append("sections", {k: row.get(k) for k in self.SECTION_KEYS})
		self.set("item_costs", [])
		for row in result["item_costs"]:
			self.append("item_costs", {k: row.get(k) for k in self.COST_KEYS})
		self.set("materials", [])
		for row in result["materials"]:
			self.append("materials", {k: row.get(k) for k in self.MATERIAL_KEYS})
		for key in self.TOTAL_KEYS:
			self.set(key, result["totals"][key])
		self.labour_rate, self.transport_rate = result["lump"]["labour_rate"], result["lump"]["transport_rate"]
		self.warnings = "\n".join(result["warnings"])
		self._derived_status = "Costed" if not result["unpriced_count"] else "Draft"
		self.inputs_snapshot = self.snapshot_json()

	def snapshot_json(self):
		"""What this estimate was calculated with, kept as it was: the cost sheet, rates and percentages, and the configuration of each opening."""
		sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, ["name", "valid_from", "currency", "modified"], as_dict=True)
		return json.dumps({
			"engine": "1.1", "calculated_on": str(now_datetime()), "cost_sheet": sheet and sheet.name, "cost_sheet_valid_from": sheet and str(sheet.valid_from),
			"cost_sheet_modified": sheet and str(sheet.modified), "cost_sheet_currency": self.cost_sheet_currency, "company_currency": self.currency,
			"conversion_rate": flt(self.conversion_rate), "overhead_percent": flt(self.overhead_percent), "margin_percent": flt(self.margin_percent),
			"contingency_percent": flt(self.contingency_percent), "contingency_amount": flt(self.contingency_amount), "tax_percent": flt(self.tax_percent),
			"project_rates": {"labour_quantity": flt(self.labour_quantity), "labour_per_opening": flt(self.labour_per_opening),
							  "transport_quantity": flt(self.transport_quantity), "transport_per_opening": flt(self.transport_per_opening),
							  "material_overrides": len(self.rate_overrides), "opening_rates": len(self.opening_rates)},
			"configurations": {row.project_opening: row.configuration for row in self.items},
		}, indent=1)

	def stale_reason(self):
		"""Why an estimate no longer matches the project, or None."""
		now = service.configuration_snapshot(self.enquiry)
		used = {row.project_opening: row.configuration for row in self.items}
		if now != used:
			return _("The openings or their approved configurations changed after this estimate was calculated. Save the estimate to recalculate it.")
		return None

	def on_update(self):
		events.set_derived(self, getattr(self, "_derived_status", None), ("Draft", "Costed"))

	def workflow_before(self, old, new):
		if new == "Submitted":
			reason = self.stale_reason()
			if reason:
				frappe.throw(reason)
			self.submitted_by, self.submitted_on = frappe.session.user, now_datetime()
		elif new == "Approved":
			sheet = frappe.db.get_value("NXG Cost Sheet", self.cost_sheet, "docstatus")
			if sheet != 1:
				frappe.throw(_("Cost Sheet {0} is no longer submitted").format(self.cost_sheet))
			reason = self.stale_reason()
			if reason:
				frappe.throw(reason)
			self.approved_by, self.approved_on = frappe.session.user, now_datetime()
		elif new == "Rejected":
			if not (self.rejection_reason or "").strip():
				frappe.throw(_("Say why the estimate is rejected"))
			self.rejection_reason = self.rejection_reason.strip()
			self.rejected_by, self.rejected_on = frappe.session.user, now_datetime()

	def workflow_after(self, old, new):
		"""Approving an estimate supersedes the earlier approved one of the enquiry and makes this the enquiry's estimate."""
		if new != "Approved":
			return
		for name in frappe.get_all("NXG Estimate", filters={"enquiry": self.enquiry, "status": "Approved", "name": ["!=", self.name]}, pluck="name"):
			frappe.db.set_value("NXG Estimate", name, "status", "Superseded")
		frappe.db.set_value("NXG Enquiry", self.enquiry, "active_estimate", self.name)
