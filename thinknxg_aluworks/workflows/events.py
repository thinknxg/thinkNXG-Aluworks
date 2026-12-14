"""Hand a workflow state change to the document that owns the business rules for it.

A document class may define `workflow_before(old, new)` (checks and field updates; runs inside validate) and `workflow_after(old, new)`
(effects on other documents; runs after the save). They are called only when the state really changed.
"""

from thinknxg_aluworks.workflows.definitions import STATE_FIELD


def _changed(doc):
	old = doc.get_doc_before_save()
	if not old or old.get(STATE_FIELD) == doc.get(STATE_FIELD):
		return None
	return old.get(STATE_FIELD), doc.get(STATE_FIELD)


def before_save(doc, method=None):
	change = _changed(doc)
	if change and hasattr(doc, "workflow_before"):
		doc.workflow_before(*change)


def after_save(doc, method=None):
	change = _changed(doc)
	if change and hasattr(doc, "workflow_after"):
		doc.workflow_after(*change)


def set_derived(doc, state, among):
	"""A state worked out from the data (Draft or Costed, say) is written after the save, outside the workflow check.

	`among` lists the states the document may be derived into; any other state (an approval state) is never overwritten."""
	if doc.get(STATE_FIELD) in among and state in among and doc.get(STATE_FIELD) != state:
		doc.db_set(STATE_FIELD, state, update_modified=False)


_VOLATILE = {"modified", "modified_by", "creation", "owner", "idx", "docstatus", "doctype", "name", "parent", "parentfield", "parenttype"}


def _plain(data, skip):
	out = {}
	for key, value in data.items():
		if key in skip or key.startswith("_"):
			continue
		out[key] = [_plain(row, skip) for row in value] if isinstance(value, list) else value
	return out


def only_changed(doc, allowed=()):
	"""True when nothing differs from the saved document except the state and the fields in `allowed` (the approval tracking fields).

	A locked document may still move to another state and record who did it; any other edit is refused."""
	old = doc.get_doc_before_save()
	if not old:
		return False
	skip = _VOLATILE | {STATE_FIELD} | set(allowed)
	return _plain(old.as_dict(), skip) == _plain(doc.as_dict(), skip)


def is_state_change(doc):
	"""True while a save only moves the document to another state (the heavy recalculation of validate can be skipped)."""
	return _changed(doc) is not None
