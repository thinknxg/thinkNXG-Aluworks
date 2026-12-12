import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.budget import rules


def execute(filters=None):
	frappe.has_permission("NXG Project Budget", "read", throw=True)
	filters = frappe._dict(filters or {})
	b = frappe.qb.DocType("NXG Project Budget")
	l = frappe.qb.DocType("NXG Budget Line")
	q = (
		frappe.qb.from_(l).join(b).on(l.parent == b.name)
		.select(b.name.as_("budget"), b.project, b.status, b.warning_percent, l.budget_head, l.category, l.description, l.source, l.budget_amount,
				l.committed_amount, l.actual_amount, l.balance_amount, l.percent_used)
		.where(l.parenttype == "NXG Project Budget")
		.orderby(b.name).orderby(l.idx)
	)
	q = q.where(b.status == (filters.get("status") or "Approved"))
	for key in ("company", "project"):
		if filters.get(key):
			q = q.where(b[key] == filters[key])
	if filters.get("budget_head"):
		q = q.where(l.budget_head == filters["budget_head"])
	rows = q.run(as_dict=True)
	for r in rows:
		r["state"] = {"ok": _("OK"), "warning": _("Warning"), "over": _("Over budget")}[rules.head_state(r.percent_used, r.warning_percent)]
	if filters.get("only_alerts"):
		rows = [r for r in rows if r.state != _("OK")]
	columns = [
		{"label": _("Budget"), "fieldname": "budget", "fieldtype": "Link", "options": "NXG Project Budget", "width": 130},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 130},
		{"label": _("Head"), "fieldname": "budget_head", "fieldtype": "Link", "options": "NXG Budget Head", "width": 120},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 160},
		{"label": _("Source"), "fieldname": "source", "fieldtype": "Data", "width": 80},
		{"label": _("Budget"), "fieldname": "budget_amount", "fieldtype": "Currency", "width": 110},
		{"label": _("Committed"), "fieldname": "committed_amount", "fieldtype": "Currency", "width": 110},
		{"label": _("Actual"), "fieldname": "actual_amount", "fieldtype": "Currency", "width": 110},
		{"label": _("Balance"), "fieldname": "balance_amount", "fieldtype": "Currency", "width": 110},
		{"label": _("% Used"), "fieldname": "percent_used", "fieldtype": "Percent", "width": 80},
		{"label": _("State"), "fieldname": "state", "fieldtype": "Data", "width": 110},
	]
	t = rules.totals(rows)
	summary = [
		{"label": _("Budget"), "value": t["total_budget"], "datatype": "Currency"},
		{"label": _("Committed"), "value": t["total_committed"], "datatype": "Currency", "indicator": "Orange"},
		{"label": _("Actual"), "value": t["total_actual"], "datatype": "Currency", "indicator": "Blue"},
		{"label": _("Balance"), "value": t["total_balance"], "datatype": "Currency", "indicator": "Green" if t["total_balance"] >= 0 else "Red"},
	]
	heads = {}
	for r in rows:
		h = heads.setdefault(r.budget_head, [0.0, 0.0])
		h[0] += flt(r.budget_amount)
		h[1] += flt(r.committed_amount) + flt(r.actual_amount)
	chart = {"data": {"labels": list(heads), "datasets": [{"name": _("Budget"), "values": [round(v[0], 2) for v in heads.values()]},
														  {"name": _("Committed + Actual"), "values": [round(v[1], 2) for v in heads.values()]}]},
			 "type": "bar"} if heads else None
	return columns, rows, None, chart, summary
