# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import add_days, cint, flt, getdate, now_datetime

from thinknxg_aluworks.prospecting import service as prospecting
from thinknxg_aluworks.quotation import pricing, service, vat
from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.workflows import events


class NXGQuotation(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		enquiry: DF.Link
		estimate: DF.Link
		version: DF.Int
		status: Literal["Draft", "Pending Approval", "Approved", "Issued", "Accepted", "Rejected", "Expired", "Superseded"] | None
		company: DF.Link | None
		quotation_to: Literal["Customer", "Prospect"] | None
		party_name: DF.DynamicLink | None
		customer: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		quotation_date: DF.Date
		valid_till: DF.Date | None
		currency: DF.Link | None
		items: DF.Table[NXGQuotationItem]
		additional_discount_percent: DF.Percent
		taxes_and_charges: DF.Link | None
		payment_terms_template: DF.Link | None
		tc_name: DF.Link | None
		expected_delivery_date: DF.Date | None
		terms: DF.TextEditor | None
		total_list: DF.Currency
		line_discount_total: DF.Currency
		net_total: DF.Currency
		additional_discount_amount: DF.Currency
		total_after_discount: DF.Currency
		effective_discount_percent: DF.Percent
		tax_total: DF.Currency
		grand_total: DF.Currency
		total_cost: DF.Currency
		margin_percent: DF.Percent
		taxes: DF.Table[NXGQuotationTax]
		approval_required: DF.Check
		approval_reason: DF.SmallText | None
		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		erp_quotation: DF.Link | None
		erp_grand_total: DF.Currency
		sales_order: DF.Link | None
		lost_reason: DF.Link | None
		lost_remarks: DF.SmallText | None
	# end: auto-generated types

	LOCKED = ("Issued", "Accepted", "Rejected", "Expired", "Superseded")
	TOTAL_KEYS = (
		"total_list", "line_discount_total", "net_total", "additional_discount_amount", "total_after_discount", "total_cost",
		"effective_discount_percent", "margin_percent", "tax_total", "grand_total",
	)
	ITEM_KEYS = (
		"project_opening", "opening_ref", "location", "configuration", "description", "width_mm", "height_mm", "quantity", "list_rate",
		"discount_percent", "unit_cost",
	)

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status in self.LOCKED:
			frappe.throw(_("A {0} quotation is locked. Create a new version instead.").format(before.status.lower()))
		self.load_enquiry()
		self.check_estimate()
		self.currency = frappe.get_cached_value("Company", self.company, "default_currency")
		self.sync_openings()
		self.price()
		self.apply_defaults()
		if before and before.status in ("Pending Approval", "Approved") and not events.is_state_change(self):
			self.reset_approval()
		if self.is_new():
			last = frappe.db.sql("select max(version) from `tabNXG Quotation` where enquiry = %s", self.enquiry)[0][0]
			self.version = (last or 0) + 1
			self.status = "Draft"
		self.title = f"{self.enquiry} Q{self.version}"

	def load_enquiry(self):
		"""Who the quotation goes to: the enquiry's Customer, else the Prospect that holds its Lead."""
		enq = frappe.db.get_value(
			"NXG Enquiry", self.enquiry, ["company", "customer", "customer_name", "project_name", "status", "prospect"], as_dict=True
		)
		if not enq:
			frappe.throw(_("Enquiry {0} was not found").format(self.enquiry))
		if self.is_new() and enq.status in ("Won", "Lost"):
			frappe.throw(_("Enquiry {0} is {1}").format(self.enquiry, enq.status))
		customer, prospect = enq.customer, enq.prospect
		if not customer and not prospect:
			# an enquiry saved before Leads and Prospects were automatic gets its own now
			doc = frappe.get_doc("NXG Enquiry", self.enquiry)
			lead, prospect = prospecting.ensure_for_enquiry(doc)
			if prospect:
				frappe.db.set_value("NXG Enquiry", self.enquiry, {"lead": lead, "prospect": prospect})
		if not customer and prospect:
			customer = frappe.db.get_value("Customer", {"prospect_name": prospect}, "name")  # converted since the enquiry was saved
		if customer:
			self.quotation_to, self.party_name, self.customer = "Customer", customer, customer
			self.customer_name = frappe.db.get_value("Customer", customer, "customer_name") or enq.customer_name
		elif prospect:
			self.quotation_to, self.party_name, self.customer = "Prospect", prospect, None
			self.customer_name = enq.customer_name or prospect
		else:
			frappe.throw(_("Enquiry {0} has no Customer or Prospect. Turn on Auto-create Prospects in Aluworks Settings, or use Create > Customer on the enquiry.").format(self.enquiry))
		self.company, self.project_name = enq.company, enq.project_name

	def check_estimate(self):
		est = frappe.db.get_value("NXG Estimate", self.estimate, ["enquiry", "status"], as_dict=True)
		if not est or est.enquiry != self.enquiry:
			frappe.throw(_("Estimate {0} does not belong to enquiry {1}").format(self.estimate, self.enquiry))
		if est.status != "Approved":
			frappe.throw(_("Estimate {0} is {1}. Quote from the approved estimate of the enquiry.").format(self.estimate, est.status))

	def sync_openings(self):
		current = [{"project_opening": r.project_opening, "discount_percent": r.discount_percent, "description": r.description} for r in self.items]
		rows = pricing.sync_with_estimate(current, service.estimate_rows(self.estimate))
		self.set("items", [])
		for row in rows:
			self.append("items", {k: row.get(k) for k in self.ITEM_KEYS})

	def price(self):
		with pricing.precision(service.currency_digits(self.company)):
			self._price()

	def _price(self):
		throw_if_errors(pricing.quotation_errors(self.as_dict() | {"items": [r.as_dict() for r in self.items]}), _("Quotation Error"))
		lines, totals = pricing.price_quotation([r.as_dict() for r in self.items], self.additional_discount_percent)
		for row, line in zip(self.items, lines):
			row.net_rate, row.amount, row.line_margin_percent = line["net_rate"], line["amount"], line["line_margin_percent"]
		for key in self.TOTAL_KEYS:
			if key in totals:
				self.set(key, totals[key])
		self.price_vat(lines, totals)
		lim = service.limits()
		reasons = pricing.approval_reasons(totals, [r.as_dict() for r in self.items], lim["max_discount"], lim["min_margin"])
		self.approval_required = 1 if reasons else 0
		self.approval_reason = "\n".join(reasons)

	def price_vat(self, lines, totals):
		"""VAT from the tax template, line by line and in total; the lines add up to the total exactly."""
		if not self.taxes_and_charges:
			self.taxes_and_charges = service.default_tax_template(self.company)
		rows = service.template_rows(self.taxes_and_charges)
		throw_if_errors(vat.template_errors(rows), _("Tax Template Error"))
		line_dicts = [dict(line, quantity=row.quantity) for line, row in zip(lines, self.items)]
		extras, tax_rows, summary = vat.vat_quotation(line_dicts, totals, rows)
		for row, extra in zip(self.items, extras):
			row.net_after_discount, row.vat_amount, row.amount_with_vat, row.rate_with_vat = (
				extra["amount_after_discount"], extra["vat_amount"], extra["amount_with_vat"], extra["rate_with_vat"],
			)
		self.set("taxes", [])
		for t in tax_rows:
			self.append("taxes", {k: t[k] for k in ("description", "charge_type", "rate", "amount", "total")})
		self.tax_total, self.grand_total = summary["tax_total"], summary["grand_total"]
		if not rows:
			frappe.msgprint(_("No Sales Taxes and Charges Template applies, so this quotation shows no VAT."), indicator="orange", alert=True)

	def apply_defaults(self):
		if not self.valid_till:
			self.valid_till = add_days(self.quotation_date, service.limits()["validity_days"])
		if getdate(self.valid_till) < getdate(self.quotation_date):
			frappe.throw(_("Valid Till cannot be before the quotation date"))
		if not self.taxes_and_charges:
			self.taxes_and_charges = service.default_tax_template(self.company)

	def reset_approval(self):
		"""Editing a quotation that was waiting for or had approval takes the approval away; it goes back to Draft after the save."""
		self._derived_status = "Draft"
		self.approved_by = self.approved_on = None

	def on_update(self):
		events.set_derived(self, getattr(self, "_derived_status", None), ("Draft", "Pending Approval", "Approved"))

	def workflow_before(self, old, new):
		"""The business rules of each state change; roles and the allowed moves belong to the quotation workflow."""
		if new == "Pending Approval" and not self.approval_required:
			frappe.throw(_("This quotation is within the limits and needs no approval. Issue it."))
		elif new == "Approved":
			self.approved_by, self.approved_on = frappe.session.user, now_datetime()
		elif new == "Draft" and old == "Pending Approval":
			self.approved_by = self.approved_on = None

	def issue(self):
		if self.status not in ("Draft", "Approved"):
			frappe.throw(_("A {0} quotation cannot be issued").format(self.status.lower()))
		if self.approval_required and self.status != "Approved":
			frappe.throw(_("This quotation needs approval before it is issued: {0}").format(self.approval_reason.replace("\n", "; ")))
		self.check_estimate()
		service.check_valid(self)
		erp = service.create_erp_quotation(self)
		if not vat.vat_matches(self.tax_total, erp["total_taxes_and_charges"]):
			frappe.msgprint(
				_("thinkNXG ERP calculated VAT {0} but this quotation shows {1}. Check the tax template and the item tax settings before sending it.").format(
					erp["total_taxes_and_charges"], self.tax_total),
				indicator="red", title=_("VAT differs"),
			)
		for name in frappe.get_all("NXG Quotation", filters={"enquiry": self.enquiry, "status": "Issued", "name": ["!=", self.name]}, pluck="name"):
			old = frappe.db.get_value("NXG Quotation", name, "erp_quotation")
			service.cancel_erp_quotation(old)
			frappe.db.set_value("NXG Quotation", name, "status", "Superseded")
		self.db_set({"status": "Issued", "erp_quotation": erp["name"], "erp_grand_total": erp["grand_total"]})
		frappe.db.set_value("NXG Enquiry", self.enquiry, "active_quotation", self.name)
		if frappe.db.get_value("NXG Enquiry", self.enquiry, "status") not in ("Won", "Lost"):
			frappe.db.set_value("NXG Enquiry", self.enquiry, "status", "Quoted")

	def accept(self, delivery_date=None):
		if self.status != "Issued":
			frappe.throw(_("Only an Issued quotation can be accepted"))
		service.check_valid(self)
		delivery_date = delivery_date or self.expected_delivery_date
		if not delivery_date:
			frappe.throw(_("Enter the delivery date for the Sales Order"))
		order, customer = service.create_sales_order(self, delivery_date)
		self.db_set({"status": "Accepted", "sales_order": order, "expected_delivery_date": delivery_date, "customer": customer})
		frappe.db.set_value("NXG Enquiry", self.enquiry, {"status": "Won", "customer": customer})
		return order

	def reject(self, reason=None, remarks=None):
		if self.status != "Issued":
			frappe.throw(_("Only an Issued quotation can be rejected"))
		service.cancel_erp_quotation(self.erp_quotation)
		self.db_set({"status": "Rejected", "lost_reason": reason, "lost_remarks": remarks})
		if frappe.db.get_value("NXG Enquiry", self.enquiry, "status") == "Quoted":
			frappe.db.set_value("NXG Enquiry", self.enquiry, "status", "Negotiation")
