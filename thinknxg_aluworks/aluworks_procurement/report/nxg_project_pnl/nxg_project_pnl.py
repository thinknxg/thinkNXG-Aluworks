import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.revision import pnl_rules as R


def get_entries(filters):
	cols = {c: frappe.db.has_column("GL Entry", c) for c in ("project_revision", "budget_head", "branch")}
	group = filters.get("group_by") or "Project"
	if group in ("Project Revision", "Budget Head", "Branch") and not cols[R.FIELD[group]]:
		frappe.throw(_("{0} is not set up as an accounting dimension on this site").format(_(group)))
	select = ", ".join(f"gl.{c}" if cols[c] else f"'' {c}" for c in cols)
	cond, values = ["gl.is_cancelled = 0", "gl.voucher_type != 'Period Closing Voucher'", "ac.root_type in ('Income', 'Expense')"], {}
	for key, column in (("company", "company"), ("project", "project"), ("cost_center", "cost_center"), ("account", "account"), ("project_revision", "project_revision"), ("budget_head", "budget_head"), ("branch", "branch")):
		if filters.get(key):
			if column in cols and not cols[column]:
				frappe.throw(_("{0} is not set up as an accounting dimension on this site").format(_(key.replace("_", " ").title())))
			cond.append(f"gl.{column} = %({key})s")
			values[key] = filters[key]
	if filters.get("from_date"):
		cond.append("gl.posting_date >= %(from_date)s")
		values["from_date"] = filters.from_date
	if filters.get("to_date"):
		cond.append("gl.posting_date <= %(to_date)s")
		values["to_date"] = filters.to_date
	if filters.get("only_projects"):
		cond.append("coalesce(gl.project, '') != ''")
	return frappe.db.sql(
		f"""select ac.root_type, gl.account, gl.project, gl.cost_center, {select}, gl.debit, gl.credit
			from `tabGL Entry` gl join `tabAccount` ac on ac.name = gl.account where {' and '.join(cond)}""", values, as_dict=True)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows = R.group_rows(get_entries(filters), filters.get("group_by") or "Project")
	t = R.totals(rows)
	label = _(filters.get("group_by") or "Project")
	columns = [
		{"fieldname": "group", "label": label, "fieldtype": "Data", "width": 220},
		{"fieldname": "income", "label": _("Income"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "expense", "label": _("Expense"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "profit", "label": _("Profit"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "margin", "label": _("Margin %"), "fieldtype": "Percent", "width": 90},
	]
	summary = [
		{"label": _("Income"), "value": t["income"], "datatype": "Currency", "indicator": "Blue"},
		{"label": _("Expense"), "value": t["expense"], "datatype": "Currency", "indicator": "Orange"},
		{"label": _("Profit"), "value": t["profit"], "datatype": "Currency", "indicator": "Green" if t["profit"] >= 0 else "Red"},
	]
	unattributed = next((r for r in rows if r["group"] == R.UNATTRIBUTED), None)
	message = _("{0} income and {1} expense is not tagged with this dimension (entries posted before it was introduced stay untagged).").format(
		frappe.format_value(unattributed["income"], {"fieldtype": "Currency"}), frappe.format_value(unattributed["expense"], {"fieldtype": "Currency"})) if unattributed and (filters.get("group_by") or "Project") != "Project" else None
	total = {"group": _("Total"), **{k: t[k] for k in ("income", "expense", "profit", "margin")}}
	return columns, rows + [total], message, None, summary
