"""Quality control rules (framework-free).

A check is either Pass/Fail (the inspector picks the result) or a Measurement (the result follows from the measured value:
it passes when it is within the tolerance of the target). A measured value of 0 means "not measured" unless the target is 0.
An inspection is complete when every mandatory check has a result. It passes when no check failed.
"""

EPS = 1e-9


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def is_measured(line):
	v = line.get("measured_value")
	if v in (None, ""):
		return False
	return _f(v) != 0 or _f(line.get("target_value")) == 0


def measurement_result(measured, target, tolerance):
	return "Pass" if abs(_f(measured) - _f(target)) <= _f(tolerance) + EPS else "Fail"


def line_result(line):
	"""The result of one line: '' when it is still open."""
	if line.get("check_type") == "Measurement":
		if not is_measured(line):
			return ""
		return measurement_result(line.get("measured_value"), line.get("target_value"), line.get("tolerance"))
	return line.get("result") if line.get("result") in ("Pass", "Fail") else ""


def evaluate(lines):
	"""Results of all lines and the verdict. status is None while a mandatory check is still open."""
	results, missing, failed = [], [], []
	for l in lines:
		r = line_result(l)
		results.append(r)
		name = l.get("description") or "check"
		if not r and l.get("mandatory"):
			missing.append(name)
		if r == "Fail":
			failed.append(name)
	status = None if missing else ("Failed" if failed else "Passed")
	if not lines:
		status = None
	return {"results": results, "missing": missing, "failed": failed, "status": status}


def pick_template(templates, stage, product_system):
	"""The enabled template of the stage for the product system, else the one for every system; None when there is none."""
	live = [t for t in templates if not t.get("disabled") and t.get("stage") == stage]
	for t in live:
		if product_system and t.get("product_system") == product_system:
			return t
	for t in live:
		if not t.get("product_system"):
			return t
	return None


def latest_status(inspections, project_opening, stage):
	"""Status of the most recent completed inspection of the opening at the stage, or None."""
	done = [i for i in inspections if i.get("project_opening") == project_opening and i.get("stage") == stage and i.get("status") in ("Passed", "Failed")]
	if not done:
		return None
	return max(done, key=lambda i: str(i.get("inspected_on") or ""))["status"]


def stage_problem(stage, opening_stage):
	"""Why an inspection of this stage cannot start yet, or None."""
	order = ["Pending", "Cutting", "Fabrication", "Glazing", "Ready"]
	if stage == "Fabrication":
		if order.index(opening_stage) < order.index("Fabrication"):
			return "The opening has not reached Fabrication yet"
	elif stage == "Final":
		if opening_stage != "Ready":
			return "A final inspection needs the opening to be Ready"
	else:
		return f"{stage} is not an inspection stage"
	return None
