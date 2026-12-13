import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.budget import service, variance as V


def month_costs(budget, accounts):
	"""{month: amount} of actual cost of a budget: value received on its BOQ's Purchase Receipts, and cost posted to the heads' accounts on the project."""
	out = {}
	if budget.boq:
		for r in frappe.db.sql(
			"""select date_format(pr.posting_date, '%%Y-%%m') m, sum(pri.base_net_amount) amount
			   from `tabPurchase Receipt Item` pri join `tabPurchase Receipt` pr on pr.name = pri.parent
			   join `tabPurchase Order Item` poi on poi.name = pri.purchase_order_item
			   join `tabMaterial Request Item` mri on mri.name = poi.material_request_item
			   join `tabNXG BOQ Item` bi on bi.name = mri.nxg_boq_item
			   where bi.parent = %(boq)s and pr.docstatus = 1 group by m""", {"boq": budget.boq}, as_dict=True):
			out[r.m] = out.get(r.m, 0.0) + flt(r.amount)
	if accounts and budget.project:
		for r in frappe.db.sql(
			"""select date_format(posting_date, '%%Y-%%m') m, sum(debit - credit) amount from `tabGL Entry`
			   where project = %(project)s and is_cancelled = 0 and account in %(accounts)s group by m""", {"project": budget.project, "accounts": list(accounts)}, as_dict=True):
			out[r.m] = out.get(r.m, 0.0) + flt(r.amount)
	return out


def execute(filters=None):
	frappe.has_permission("NXG Project Budget", "read", throw=True)
	filters = frappe._dict(filters or {})
	f = {"status": filters.get("status") or "Approved", "docstatus": ["<", 2]}
	for key in ("company", "project"):
		if filters.get(key):
			f[key] = filters[key]
	budgets = frappe.get_all("NXG Project Budget", filters=f, fields=["name", "project", "boq", "total_budget"], order_by="project, name")
	accounts = service.head_accounts()
	rows = []
	for b in budgets:
		months = month_costs(b, accounts)
		per = [{"month": m, "project": b.project, "budget": b.name, "actual": round(v, 2), "revised_budget": flt(b.total_budget)} for m, v in sorted(months.items())]
		for r in V.cumulative(per):
			r["percent_of_budget"] = round(r["cumulative_actual"] / r["revised_budget"] * 100, 2) if r["revised_budget"] else 0.0
			r["remaining"] = round(r["revised_budget"] - r["cumulative_actual"], 2)
			rows.append(r)
	if filters.get("from_month"):
		rows = [r for r in rows if r["month"] >= filters["from_month"]]
	if filters.get("to_month"):
		rows = [r for r in rows if r["month"] <= filters["to_month"]]
	columns = [
		{"label": _("Month"), "fieldname": "month", "fieldtype": "Data", "width": 90},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 130},
		{"label": _("Budget"), "fieldname": "budget", "fieldtype": "Link", "options": "NXG Project Budget", "width": 130},
		{"label": _("Actual in Month"), "fieldname": "actual", "fieldtype": "Currency", "width": 120},
		{"label": _("Cumulative Actual"), "fieldname": "cumulative_actual", "fieldtype": "Currency", "width": 130},
		{"label": _("Revised Budget"), "fieldname": "revised_budget", "fieldtype": "Currency", "width": 120},
		{"label": _("% of Budget Used"), "fieldname": "percent_of_budget", "fieldtype": "Percent", "width": 110},
		{"label": _("Remaining Budget"), "fieldname": "remaining", "fieldtype": "Currency", "width": 120},
	]
	month_totals = {}
	for r in rows:
		month_totals[r["month"]] = month_totals.get(r["month"], 0.0) + r["actual"]
	chart = None
	if filters.get("project") and rows:
		chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [
			{"name": _("Cumulative Actual"), "values": [r["cumulative_actual"] for r in rows]},
			{"name": _("Revised Budget"), "values": [r["revised_budget"] for r in rows]}]}, "type": "line"}
	elif month_totals:
		chart = {"data": {"labels": sorted(month_totals), "datasets": [{"name": _("Actual in Month"), "values": [round(month_totals[m], 2) for m in sorted(month_totals)]}]}, "type": "bar"}
	summary = [{"label": _("Actual in Period"), "value": round(sum(r["actual"] for r in rows), 2), "datatype": "Currency", "indicator": "Blue"}]
	return columns, rows, None, chart, summary
