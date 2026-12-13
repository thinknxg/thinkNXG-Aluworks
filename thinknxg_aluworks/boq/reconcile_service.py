"""Material reconciliation of a BOQ: live quantities from the procurement and stock documents, never from stored counters."""

import frappe
from frappe.utils import flt

from thinknxg_aluworks.boq import reconcile_rules as R
from thinknxg_aluworks.boq import service as boq_service

# Stock leaves a project when an issue or a consumption entry takes it from a warehouse without putting it in another
CONSUMPTION_TYPES = ("Material Issue", "Material Consumption for Manufacture")


def consumed_by_item(project, items):
	"""{item_code: quantity issued to the project} from submitted Stock Entries."""
	if not project or not items:
		return {}
	rows = frappe.db.sql(
		"""select d.item_code, sum(d.qty) qty from `tabStock Entry Detail` d join `tabStock Entry` s on s.name = d.parent
		   where s.docstatus = 1 and s.stock_entry_type in %(types)s and coalesce(d.project, s.project) = %(project)s
			 and d.item_code in %(items)s and coalesce(d.s_warehouse, '') != '' and coalesce(d.t_warehouse, '') = ''
		   group by d.item_code""", {"types": list(CONSUMPTION_TYPES), "project": project, "items": list(items)}, as_dict=True)
	return {r.item_code: flt(r.qty) for r in rows}


def revision_changes(boq):
	"""{BOQ row: net quantity change} and the removed rows, both from the applied revisions of the BOQ."""
	rows = frappe.db.sql(
		"""select i.boq_row, i.item_code, i.item_name, i.uom, i.change_type, i.old_qty, i.old_rate, i.qty_variance, r.name request
		   from `tabNXG BOQ Revision Item` i join `tabNXG BOQ Revision Request` r on r.name = i.parent
		   where r.boq = %s and r.status = 'Applied' and i.change_type in ('Modified', 'Removed') order by r.approved_on""", boq, as_dict=True)
	changes, removed = {}, []
	for r in rows:
		changes.setdefault(r.boq_row, []).append(r.qty_variance)
		if r.change_type == "Removed":
			removed.append(r)
	return {k: R.revision_change(v) for k, v in changes.items()}, removed


def reconcile_boq(boq_name, overrides=None):
	"""One reconciliation row per BOQ row, plus a row for each item a revision removed. overrides: {BOQ row: wanted quantity} to preview a revision."""
	boq = frappe.get_doc("NXG Project BOQ", boq_name)
	requested, ordered, received = boq_service.counters(boq)
	consumed = consumed_by_item(boq.project, {r.item_code for r in boq.items})
	changes, removed = revision_changes(boq.name)
	out = []
	for row in boq.items:
		need = flt((overrides or {}).get(row.name, row.boq_qty))
		fig = R.reconcile(need, requested.get(row.name, 0), ordered.get(row.name, 0), received.get(row.name, 0), consumed.get(row.item_code, 0), row.rate)
		out.append(dict(fig, boq=boq.name, project=boq.project, company=boq.company, boq_row=row.name, item_code=row.item_code, item_name=row.item_name,
						uom=row.uom, rate=flt(row.rate), boq_qty=need, revision_change=changes.get(row.name, 0.0), requested=requested.get(row.name, 0.0),
						ordered=ordered.get(row.name, 0.0), received=received.get(row.name, 0.0), consumed=consumed.get(row.item_code, 0.0),
						revision_request=row.get("revision_request")))
	for r in removed:
		fig = R.reconcile(0, 0, 0, 0, 0, r.old_rate)
		out.append(dict(fig, boq=boq.name, project=boq.project, company=boq.company, boq_row=r.boq_row, item_code=r.item_code, item_name=r.item_name,
						uom=r.uom, rate=flt(r.old_rate), boq_qty=0.0, revision_change=-flt(r.old_qty), requested=0.0, ordered=0.0, received=0.0, consumed=0.0,
						revision_request=r.request, status=R.REMOVED))
	return out


def preview(request):
	"""What approving a revision request would mean for procurement: the same figures, with the proposed quantities."""
	doc = frappe.get_doc("NXG BOQ Revision Request", request)
	wanted = {r.boq_row: (0.0 if r.remove else flt(r.new_qty)) for r in doc.items if r.boq_row}
	return reconcile_boq(doc.boq, overrides=wanted)
