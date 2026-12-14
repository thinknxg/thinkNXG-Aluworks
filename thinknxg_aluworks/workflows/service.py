"""Take a workflow action from code (the demo, tests, jobs) through thinkNXG's own engine, so roles, conditions and history all apply."""

import frappe

from thinknxg_aluworks.workflows.definitions import STATE_FIELD


def apply(doctype, name, action, **values):
	"""Apply a workflow action as the current user and return the new state. Raises when the action is not allowed.

	`values` are saved on the document first (a reason, for example), the same way the form saves them before the action."""
	from frappe.model.workflow import apply_workflow

	if values:
		doc = frappe.get_doc(doctype, name)
		doc.update(values)
		doc.save()
	doc = apply_workflow({"doctype": doctype, "name": name}, action)
	return doc.get(STATE_FIELD)


def actions(doctype, name):
	"""The actions the current user may take now, by name."""
	from frappe.model.workflow import get_transitions

	return sorted({t.action for t in get_transitions(frappe.get_doc(doctype, name))})
