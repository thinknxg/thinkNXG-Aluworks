# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from frappe.utils import flt

from thinknxg_aluworks.procurement import service


class NXGMaterialRequirement(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		title: DF.Data | None
		sales_order: DF.Link
		nxg_quotation: DF.Link | None
		enquiry: DF.Link | None
		estimate: DF.Link | None
		status: Literal["Draft", "Planned", "Closed", "Cancelled"] | None
		company: DF.Link | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		warehouse: DF.Link | None
		required_by: DF.Date | None
		planned_on: DF.Datetime | None
		short_items: DF.Int
		fully_covered: DF.Check
		items: DF.Table[NXGRequirementItem]
		lines: DF.Table[NXGRequirementLine]
		warnings: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		self.check_order()
		if self.status in ("Draft", "Planned"):
			if not self.warehouse:
				self.warehouse = service.settings().get("default_source_warehouse")
			service.fill_items(self)
			self.title = f"{self.sales_order} materials"

	def check_order(self):
		facts = service.sales_order_facts(self.sales_order)
		self.company = facts.company
		clash = frappe.db.get_value(
			"NXG Material Requirement", {"sales_order": self.sales_order, "status": ["in", ["Draft", "Planned"]], "name": ["!=", self.name or ""]}
		)
		if clash and self.status in ("Draft", "Planned"):
			frappe.throw(_("Sales Order {0} already has the open requirement {1}").format(self.sales_order, clash))

	def plan_materials(self):
		if self.status not in ("Draft", "Planned"):
			frappe.throw(_("A {0} requirement cannot be planned").format(self.status.lower()))
		if frappe.db.get_value("Sales Order", self.sales_order, "docstatus") != 1:
			frappe.throw(_("Submit Sales Order {0} before planning its materials").format(self.sales_order))
		if not self.warehouse:
			frappe.throw(_("Choose the warehouse to plan from"))
		service.plan(self)
		self.save()

	def request_materials(self):
		if self.status != "Planned":
			frappe.throw(_("Plan the requirement before requesting materials"))
		name = service.request_materials(self)
		if name:
			self.save()
		return name

	def close_requirement(self, cancel=False):
		if self.status not in ("Draft", "Planned"):
			frappe.throw(_("Only an open requirement can be closed"))
		if cancel:
			submitted = frappe.get_all("Material Request", filters={"nxg_requirement": self.name, "docstatus": 1}, pluck="name")
			if submitted:
				frappe.throw(_("Cancel the submitted Material Requests first: {0}").format(", ".join(submitted)))
		service.release(self.name)
		for row in self.lines:
			row.reserved_qty = 0
		self.status = "Cancelled" if cancel else "Closed"
		self.save()
