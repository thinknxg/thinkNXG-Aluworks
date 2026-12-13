"""Project P&L grouping rules (framework-free)."""

UNATTRIBUTED = "Unattributed"
GROUPS = ("Project", "Project Revision", "Budget Head", "Cost Center", "Branch", "Account")
FIELD = {"Project": "project", "Project Revision": "project_revision", "Budget Head": "budget_head", "Cost Center": "cost_center", "Branch": "branch", "Account": "account"}


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def group_rows(entries, group_by):
	"""entries: [{root_type Income/Expense, debit, credit, <dimension fields>}] -> one row per group value.

	Income is credit less debit, expense is debit less credit. Entries without the dimension are grouped as Unattributed, never dropped,
	so the groups always add up to the whole."""
	key = FIELD[group_by]
	out = {}
	for e in entries:
		if e.get("root_type") not in ("Income", "Expense"):
			continue
		name = e.get(key) or UNATTRIBUTED
		row = out.setdefault(name, {"group": name, "income": 0.0, "expense": 0.0})
		if e["root_type"] == "Income":
			row["income"] += _f(e.get("credit")) - _f(e.get("debit"))
		else:
			row["expense"] += _f(e.get("debit")) - _f(e.get("credit"))
	rows = []
	for row in out.values():
		row["income"], row["expense"] = round(row["income"], 2), round(row["expense"], 2)
		row["profit"] = round(row["income"] - row["expense"], 2)
		row["margin"] = round(row["profit"] / row["income"] * 100, 2) if abs(row["income"]) > 0.005 else 0.0
		rows.append(row)
	rows.sort(key=lambda r: (r["group"] == UNATTRIBUTED, r["group"]))
	return rows


def totals(rows):
	income = round(sum(r["income"] for r in rows), 2)
	expense = round(sum(r["expense"] for r in rows), 2)
	profit = round(income - expense, 2)
	return {"income": income, "expense": expense, "profit": profit, "margin": round(profit / income * 100, 2) if abs(income) > 0.005 else 0.0}


def budget_figures(original, revised, committed, actual):
	"""Available is what is left of the revised budget after commitments and actuals; variance is revised against original."""
	original, revised, committed, actual = _f(original), _f(revised), _f(committed), _f(actual)
	return {"available": round(revised - committed - actual, 2), "revision_variance": round(revised - original, 2),
			"percent_used": round((committed + actual) / revised * 100, 2) if abs(revised) > 0.005 else 0.0}
