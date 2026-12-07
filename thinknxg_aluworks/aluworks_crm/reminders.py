"""Daily scheduler job: ToDo reminders for enquiries whose follow-up is due."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from thinknxg_aluworks.utils.enquiry_rules import CLOSED_FOR_REMINDERS


def send_followup_reminders():
	"""Create one open ToDo per due enquiry/day for the sales representative (or the owner). Idempotent."""
	today = getdate(nowdate())
	rows = frappe.get_all(
		"NXG Enquiry",
		filters={"status": ["not in", list(CLOSED_FOR_REMINDERS)], "next_follow_up_date": ["<=", today]},
		fields=["name", "sales_representative", "owner", "project_name", "customer_name", "next_follow_up_date"],
	)
	created = 0
	for row in rows:
		user = row.sales_representative or row.owner
		if not user or not frappe.db.get_value("User", user, "enabled"):
			continue
		exists = frappe.db.exists(
			"ToDo",
			{
				"reference_type": "NXG Enquiry", "reference_name": row.name, "allocated_to": user,
				"date": row.next_follow_up_date, "status": "Open",
			},
		)
		if exists:
			continue
		frappe.get_doc(
			{
				"doctype": "ToDo", "allocated_to": user, "reference_type": "NXG Enquiry", "reference_name": row.name,
				"date": row.next_follow_up_date, "priority": "Medium", "status": "Open", "assigned_by": "Administrator",
				"description": _("Follow up with {0} on {1} ({2})").format(row.customer_name, row.project_name, row.name),
			}
		).insert(ignore_permissions=True)
		created += 1
	return created
