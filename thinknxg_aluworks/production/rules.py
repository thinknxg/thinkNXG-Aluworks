"""Production order rules (framework-free): stages, progress and who may move an opening."""

STAGES = ["Pending", "Cutting", "Fabrication", "Glazing", "Ready"]
WEIGHT = {"Pending": 0.0, "Cutting": 25.0, "Fabrication": 50.0, "Glazing": 75.0, "Ready": 100.0}
LIVE = ("Released", "In Progress", "Completed")


def stage_index(stage):
	return STAGES.index(stage) if stage in STAGES else 0


def progress_percent(openings):
	"""Quantity-weighted progress of the openings: Pending 0, Cutting 25, Fabrication 50, Glazing 75, Ready 100."""
	total = sum(max(int(o.get("quantity") or 0), 0) for o in openings)
	if not total:
		return 0.0
	done = sum(max(int(o.get("quantity") or 0), 0) * WEIGHT.get(o.get("stage"), 0.0) for o in openings)
	return round(done / total, 2)


def status_for(current, openings):
	"""The status that follows from the stages. Only a released order moves between Released, In Progress and Completed."""
	if current not in LIVE:
		return current
	stages = [o.get("stage") or "Pending" for o in openings]
	if stages and all(s == "Ready" for s in stages):
		return "Completed"
	if any(s != "Pending" for s in stages):
		return "In Progress"
	return "Released"


def stage_change_problem(old, new, supervisor):
	"""None when the move is allowed, else the reason. A machine operator moves an opening one step forward; a supervisor or planner any way."""
	if new not in STAGES:
		return f"{new} is not a stage"
	if old == new:
		return f"The opening is already {new}"
	if supervisor:
		return None
	if stage_index(new) != stage_index(old) + 1:
		return f"Move to {STAGES[min(stage_index(old) + 1, len(STAGES) - 1)]} next, or ask a supervisor to change it"
	return None


def started(openings):
	return any((o.get("stage") or "Pending") != "Pending" for o in openings)


# ---------------------------------------------------------------- finished goods (v1.2.0)
def finished_item_code(sales_order, opening_ref):
	"""The stock item of one opening of one Sales Order, for example FG-SAL-ORD-2026-00012-W01."""
	import re

	clean = re.sub(r"[^A-Za-z0-9]+", "-", f"{sales_order}-{opening_ref}").strip("-")
	return f"FG-{clean}"[:140]


def allocate(total, weights, places=6):
	"""Split `total` in proportion to `weights`. The parts add up to the total exactly: the last part takes the rounding remainder."""
	weights = [max(float(w or 0), 0.0) for w in weights]
	if not weights:
		return []
	basis = sum(weights)
	if basis <= 0:
		weights, basis = [1.0] * len(weights), float(len(weights))
	parts, given = [], 0.0
	for i, w in enumerate(weights):
		part = round(total - given, places) if i == len(weights) - 1 else round(total * w / basis, places)
		parts.append(part)
		given += part
	return parts


def allocate_materials(materials, weights, places=6):
	"""`materials` is a list of (item, uom, qty). Returns, for each weight, the list of (item, uom, qty) that opening takes. Zero quantities are left out."""
	shares = [[] for _ in weights]
	for item, uom, qty in materials:
		for i, part in enumerate(allocate(qty, weights, places)):
			if part > 0:
				shares[i].append((item, uom, part))
	return shares
