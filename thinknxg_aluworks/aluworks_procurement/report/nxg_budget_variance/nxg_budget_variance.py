import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.budget import variance as V

GROUPS = {"Project": "project", "Category": "category", "Budget Head": "budget_head"}


def get_budgets(filters):
	f = {"status": filters.get("status") or "Approved", "docstatus": ["<", 2]}
	for key in ("company", "project"):
		if filters.get(key):
			f[key] = filters[key]
	return frappe.get_all("NXG Project Budget", filters=f, fields=["name", "project", "company", "status", "warning_percent", "total_budget"], order_by="name")


def collect(filters):
	"""{group: {"parts": [...], "budgets": set, "original": float, "warning": float}} for the chosen grouping."""
	group_by = filters.get("group_by") or "Project"
	key = GROUPS.get(group_by, "project")
	budgets = get_budgets(filters)
	if not budgets:
		return {}
	names = [b.name for b in budgets]
	lines = frappe.get_all(
		"NXG Budget Line", filters={"parent": ["in", names], "parenttype": "NXG Project Budget"},
		fields=["parent", "budget_head", "category", "budget_amount", "committed_amount", "actual_amount"], order_by="parent, idx", limit_page_length=0,
	)
	revisions = {}
	for r in frappe.get_all("NXG Budget Revision", filters={"parent": ["in", names], "parenttype": "NXG Project Budget"}, fields=["parent", "revision_no", "total_before"], limit_page_length=0):
		revisions.setdefault(r.parent, []).append(r)
	progress = {p: flt(frappe.db.get_value("Project", p, "percent_complete")) for p in {b.project for b in budgets if b.project}}
	by_name = {b.name: b for b in budgets}
	out = {}
	for b in budgets:
		if group_by == "Project":
			g = out.setdefault(b.project, {"parts": [], "budgets": set(), "original": 0.0, "warning": []})
			g["original"] += V.original_budget(b.total_budget, revisions.get(b.name))
	for l in lines:
		b = by_name[l.parent]
		if filters.get("category") and l.category != filters["category"]:
			continue
		group = {"project": b.project, "category": l.category or _("Uncategorised"), "budget_head": l.budget_head}[key]
		g = out.setdefault(group, {"parts": [], "budgets": set(), "original": 0.0, "warning": []})
		g["parts"].append(V.line_metrics(l, progress.get(b.project)))
		g["budgets"].add(b.name)
		g["warning"].append(flt(b.warning_percent) or 80)
	return out


def execute(filters=None):
	frappe.has_permission("NXG Project Budget", "read", throw=True)
	filters = frappe._dict(filters or {})
	group_by = filters.get("group_by") or "Project"
	rows = []
	for group, g in collect(filters).items():
		if not g["parts"]:
			continue
		row = V.summarise(g["parts"], min(g["warning"]) if g["warning"] else 80)
		row.update({"group": group, "budgets": len(g["budgets"])})
		if group_by == "Project":
			row["original_budget"] = round(g["original"], 2)
			row["approved_changes"] = round(row["revised_budget"] - g["original"], 2)
		rows.append(row)
	if filters.get("only_alerts"):
		rows = [r for r in rows if r["needs_attention"]]
	rows.sort(key=lambda r: (r["variance"], r["group"] or ""))
	label = {"Project": _("Project"), "Category": _("Category"), "Budget Head": _("Budget Head")}[group_by]
	link = {"Project": ("Link", "Project"), "Category": ("Data", None), "Budget Head": ("Link", "NXG Budget Head")}[group_by]
	columns = [{"label": label, "fieldname": "group", "fieldtype": link[0], "options": link[1], "width": 170}]
	if group_by == "Project":
		columns += [
			{"label": _("Original Budget"), "fieldname": "original_budget", "fieldtype": "Currency", "width": 120},
			{"label": _("Approved Changes"), "fieldname": "approved_changes", "fieldtype": "Currency", "width": 120},
		]
	columns += [
		{"label": _("Revised Budget"), "fieldname": "revised_budget", "fieldtype": "Currency", "width": 120},
		{"label": _("Committed"), "fieldname": "committed", "fieldtype": "Currency", "width": 110},
		{"label": _("Actual"), "fieldname": "actual", "fieldtype": "Currency", "width": 110},
		{"label": _("Variance"), "fieldname": "variance", "fieldtype": "Currency", "width": 110},
		{"label": _("Variance %"), "fieldname": "variance_percent", "fieldtype": "Percent", "width": 90},
		{"label": _("Over Budget By"), "fieldname": "overrun", "fieldtype": "Currency", "width": 110},
		{"label": _("Estimate to Complete"), "fieldname": "estimate_to_complete", "fieldtype": "Currency", "width": 130},
		{"label": _("Forecast Cost"), "fieldname": "forecast", "fieldtype": "Currency", "width": 120},
		{"label": _("Forecast Variance"), "fieldname": "forecast_variance", "fieldtype": "Currency", "width": 120},
		{"label": _("Alert"), "fieldname": "alert", "fieldtype": "Data", "width": 130},
		{"label": _("Over Budget"), "fieldname": "over_budget", "fieldtype": "Int", "width": 1, "hidden": 1},
		{"label": _("Needs Attention"), "fieldname": "needs_attention", "fieldtype": "Int", "width": 1, "hidden": 1},
	]
	revised = sum(r["revised_budget"] for r in rows)
	actual = sum(r["actual"] for r in rows)
	summary = [
		{"label": _("Revised Budget"), "value": round(revised, 2), "datatype": "Currency"},
		{"label": _("Actual to Date"), "value": round(actual, 2), "datatype": "Currency", "indicator": "Blue"},
		{"label": _("Overruns"), "value": round(sum(r["overrun"] for r in rows), 2), "datatype": "Currency", "indicator": "Red"},
		{"label": _("Unspent Where Under Budget"), "value": round(sum(r["variance"] for r in rows if r["variance"] > 0), 2), "datatype": "Currency", "indicator": "Green"},
		{"label": _("Need Attention"), "value": sum(r["needs_attention"] for r in rows), "datatype": "Int", "indicator": "Orange"},
	]
	chart = {"data": {"labels": [r["group"] for r in rows], "datasets": [
		{"name": _("Revised Budget"), "values": [r["revised_budget"] for r in rows]},
		{"name": _("Actual"), "values": [r["actual"] for r in rows]},
		{"name": _("Forecast Cost"), "values": [r["forecast"] for r in rows]}]}, "type": "bar"} if rows else None
	return columns, rows, None, chart, summary
