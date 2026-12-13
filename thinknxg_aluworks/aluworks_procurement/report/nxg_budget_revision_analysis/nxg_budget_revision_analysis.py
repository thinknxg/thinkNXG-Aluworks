import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.budget import revision_service as S
from thinknxg_aluworks.revision import pnl_rules as R


def execute(filters=None):
	filters = frappe._dict(filters or {})
	f = {"status": ["in", ["Approved", "Closed"]]}
	for key in ("company", "project"):
		if filters.get(key):
			f[key] = filters[key]
	if filters.get("budget"):
		f["name"] = filters.budget
	rows = []
	for name in frappe.get_all("NXG Project Budget", filters=f, pluck="name", order_by="name"):
		budget = frappe.get_doc("NXG Project Budget", name)
		original = S.original_by_line(name)
		for l in budget.lines:
			if filters.get("budget_head") and l.budget_head != filters.budget_head:
				continue
			fig = R.budget_figures(original.get(l.name), l.budget_amount, l.committed_amount, l.actual_amount)
			rows.append({"budget": name, "project": budget.project, "budget_head": l.budget_head, "description": l.description,
						 "original": flt(original.get(l.name)), "revised": flt(l.budget_amount), "committed": flt(l.committed_amount), "actual": flt(l.actual_amount), **fig})
	if filters.get("only_revised"):
		rows = [r for r in rows if abs(r["revision_variance"]) > 0.005]
	columns = [
		{"fieldname": "budget", "label": _("Budget"), "fieldtype": "Link", "options": "NXG Project Budget", "width": 130},
		{"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 120},
		{"fieldname": "budget_head", "label": _("Budget Head"), "fieldtype": "Link", "options": "NXG Budget Head", "width": 140},
		{"fieldname": "description", "label": _("Description"), "fieldtype": "Data", "width": 160},
		{"fieldname": "original", "label": _("Original"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "revised", "label": _("Revised"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "revision_variance", "label": _("Revision Change"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "committed", "label": _("Committed"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "actual", "label": _("Actual"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "available", "label": _("Available"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "percent_used", "label": _("Used %"), "fieldtype": "Percent", "width": 80},
	]
	total = {k: round(sum(r[k] for r in rows), 2) for k in ("original", "revised", "revision_variance", "committed", "actual", "available")}
	total.update({"budget_head": _("Total"), "percent_used": round((total["committed"] + total["actual"]) / total["revised"] * 100, 2) if abs(total["revised"]) > 0.005 else 0.0})
	summary = [
		{"label": _("Original"), "value": total["original"], "datatype": "Currency", "indicator": "Blue"},
		{"label": _("Revised"), "value": total["revised"], "datatype": "Currency", "indicator": "Orange"},
		{"label": _("Available"), "value": total["available"], "datatype": "Currency", "indicator": "Green" if total["available"] >= 0 else "Red"},
	]
	return columns, rows + ([total] if rows else []), None, None, summary
