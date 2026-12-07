# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from thinknxg_aluworks.utils.errors import throw_if_errors
from thinknxg_aluworks.utils.survey import opening_key, row_derived, series_warnings, survey_errors, totals


class NXGSiteSurvey(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from typing import Literal

		from frappe.types import DF

		enquiry: DF.Link
		company: DF.Link | None
		survey_date: DF.Date
		surveyor: DF.Link
		site_contact: DF.Data | None
		customer_name: DF.Data | None
		project_name: DF.Data | None
		project_location: DF.Data | None
		measurements: DF.Table[NXGSiteMeasurement]
		total_openings: DF.Int
		total_area_sqm: DF.Float
		customer_approval: DF.Check
		customer_approved_by: DF.Data | None
		customer_approval_date: DF.Date | None
		site_notes: DF.Text | None
		amended_from: DF.Link | None
	# end: auto-generated types

	def validate(self):
		throw_if_errors(survey_errors(self.as_dict()))
		for row in self.measurements:
			row.update(row_derived(row.as_dict()))
			self._warn_series(row)
		self.update(totals([dict(r.as_dict(), **row_derived(r.as_dict())) for r in self.measurements]))
		enquiry = frappe.db.get_value("NXG Enquiry", self.enquiry, ["status"], as_dict=True)
		if enquiry and enquiry.status in ("Won", "Lost"):
			frappe.throw(_("Enquiry {0} is {1}; surveys can no longer be added").format(self.enquiry, enquiry.status))

	def _warn_series(self, row):
		if not row.product_series:
			return
		limits = frappe.db.get_value(
			"NXG Product Series", row.product_series,
			["min_width_mm", "max_width_mm", "min_height_mm", "max_height_mm"], as_dict=True,
		)
		for message in series_warnings(row.as_dict(), limits):
			frappe.msgprint(_("Row {0}: {1}").format(row.idx, message), indicator="orange", alert=True)

	def on_submit(self):
		self.apply_openings()
		status = frappe.db.get_value("NXG Enquiry", self.enquiry, "status")
		if status in ("Open", "Survey Pending"):
			frappe.db.set_value("NXG Enquiry", self.enquiry, "status", "Survey Done")

	def apply_openings(self):
		"""Upsert one Project Opening per opening_key. A re-survey bumps the revision and keeps history in the version log."""
		for row in self.measurements:
			key = opening_key(self.enquiry, row.as_dict())
			existing = frappe.db.get_value("NXG Project Opening", {"opening_key": key}, "name")
			doc = frappe.get_doc("NXG Project Opening", existing) if existing else frappe.new_doc("NXG Project Opening")
			revision = (doc.revision or 0) + 1 if existing else 1
			doc.update(
				{
					"opening_key": key, "enquiry": self.enquiry, "opening_ref": row.opening_ref, "status": "Active",
					"source_survey": self.name, "revision": revision, "building": row.building, "floor": row.floor,
					"room": row.room, "product_category": row.product_category, "product_system": row.product_system,
					"product_series": row.product_series, "quantity": row.quantity, "width_mm": row.width_mm,
					"height_mm": row.height_mm, "wall_thickness_mm": row.wall_thickness_mm,
					"sill_level_mm": row.sill_level_mm, "lintel_level_mm": row.lintel_level_mm,
					"installation_type": row.installation_type, "opening_direction": row.opening_direction,
					"frame_requirement": row.frame_requirement, "site_conditions": row.site_conditions,
					"photo": row.photo, "sketch": row.sketch, "remarks": row.remarks,
				}
			)
			doc.flags.from_survey = True
			doc.save(ignore_permissions=True) if existing else doc.insert(ignore_permissions=True)

	def on_cancel(self):
		"""Openings that came from this survey are superseded; an amended survey re-activates them on submit."""
		for name in frappe.get_all("NXG Project Opening", {"source_survey": self.name, "status": "Active"}, pluck="name"):
			frappe.db.set_value("NXG Project Opening", name, "status", "Superseded")
