"""Test helper: act as a real user who holds exactly the given roles, so the native workflow checks run for real."""

import frappe


def act_as(case, *roles):
	"""Sign in as a test user with exactly these roles for the rest of the test; the original user comes back on cleanup."""
	email = "wf-" + "-".join(r.lower().replace(" ", "") for r in roles) + "@example.com"
	if not frappe.db.exists("User", email):
		frappe.get_doc({"doctype": "User", "email": email, "first_name": "WF", "send_welcome_email": 0, "enabled": 1}).insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	user.set("roles", [])
	for role in roles:
		user.append("roles", {"role": role})
	user.save(ignore_permissions=True)
	frappe.clear_cache(user=email)
	previous = frappe.session.user
	frappe.set_user(email)
	case.addCleanup(frappe.set_user, previous)
	return email
