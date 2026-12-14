"""Create and keep the Workflow records of thinkNXG Aluworks. Idempotent; never overwrites a workflow someone else changed."""

import json

import frappe

from thinknxg_aluworks.workflows import definitions


def ensure_workflows():
	"""Called on install and after every migrate. Returns {document type: created | updated | current | customised | other workflow active}."""
	return {doctype: ensure_workflow(doctype) for doctype in definitions.WORKFLOWS}


def _master(doctype, field, name, **values):
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, field: name, **values}).insert(ignore_permissions=True)


def _live(doc):
	"""A Workflow record read back as a definition."""
	return {
		"workflow_state_field": doc.workflow_state_field, "confirm": bool(doc.enable_action_confirmation),
		"states": [{"state": r.state, "allow_edit": [r.allow_edit]} for r in doc.states],
		"transitions": [{"state": t.state, "action": t.action, "next_state": t.next_state, "allowed": t.allowed, "condition": t.condition} for t in doc.transitions],
	}


def _live_digest(doc):
	merged = {}
	for row in _live(doc)["states"]:
		merged.setdefault(row["state"], set()).update(row["allow_edit"])
	data = _live(doc)
	data["states"] = [{"state": s, "allow_edit": sorted(r)} for s, r in merged.items()]
	return definitions.digest(data)


def ensure_workflow(doctype):
	defn = definitions.build(doctype)
	name = defn["workflow_name"]
	other = frappe.db.get_value("Workflow", {"document_type": doctype, "is_active": 1, "name": ["!=", name]}, "name")
	if other:
		return "other workflow active"
	digest = definitions.digest(defn)
	if frappe.db.exists("Workflow", name):
		doc = frappe.get_doc("Workflow", name)
		recorded = (json.loads(doc.workflow_data or "{}") or {}).get("thinknxg_aluworks")
		if recorded == digest:
			if not doc.is_active:
				return "customised"
			return "current"
		if not recorded or recorded != _live_digest(doc):
			return "customised"
		doc.set("states", [])
		doc.set("transitions", [])
		state = "updated"
	else:
		doc = frappe.new_doc("Workflow")
		state = "created"
	for row in defn["states"]:
		_master("Workflow State", "workflow_state_name", row["state"], style=row["style"])
	for t in defn["transitions"]:
		_master("Workflow Action Master", "workflow_action_name", t["action"])
	doc.update({
		"workflow_name": name, "document_type": doctype, "is_active": 1, "override_status": 0, "send_email_alert": 0,
		"enable_action_confirmation": 1 if defn["confirm"] else 0, "workflow_state_field": defn["workflow_state_field"], "workflow_data": json.dumps({"thinknxg_aluworks": digest}),
	})
	for row in defn["states"]:
		for role in row["allow_edit"]:
			doc.append("states", {"state": row["state"], "doc_status": "0", "allow_edit": role, "send_email": 0})
	for t in defn["transitions"]:
		doc.append("transitions", {
			"state": t["state"], "action": t["action"], "next_state": t["next_state"], "allowed": t["allowed"],
			"allow_self_approval": 1, "condition": t["condition"] or None,
		})
	doc.flags.ignore_permissions = True
	doc.save()
	frappe.clear_cache(doctype=doctype)
	return state
