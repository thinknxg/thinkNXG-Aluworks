"""Dispatch and installation rules (framework-free)."""

INSTALL_WEIGHT = {"Pending": 0.0, "In Progress": 50.0, "Installed": 100.0}
DONE_JOB = ("Completed", "Cancelled")


def remaining(ordered, dispatched):
	return {k: max(int(v or 0) - int(dispatched.get(k, 0) or 0), 0) for k, v in ordered.items()}


def dispatch_problems(lines, ordered, dispatched, stages, qc, require_qc, final_checks=True):
	"""Reasons a dispatch note cannot go out. lines: [{project_opening, opening_ref, quantity}].

	ordered, dispatched: {opening: quantity}; stages: {opening: production stage}; qc: {opening: latest Final inspection status}.
	With final_checks off only the quantities are checked (used while the note is still a draft).
	"""
	problems, seen = [], set()
	left = remaining(ordered, dispatched)
	for l in lines:
		ref = l.get("opening_ref") or l.get("project_opening")
		o = l.get("project_opening")
		qty = int(l.get("quantity") or 0)
		if o in seen:
			problems.append(f"{ref} is on the note twice")
			continue
		seen.add(o)
		if o not in ordered:
			problems.append(f"{ref} is not an opening of this order")
			continue
		if qty <= 0:
			problems.append(f"{ref}: the quantity must be more than 0")
		elif qty > left[o]:
			problems.append(f"{ref}: {qty} loaded but only {left[o]} left to send")
		if final_checks:
			if stages.get(o) != "Ready":
				problems.append(f"{ref} is not Ready in production")
			if require_qc and qc.get(o) != "Passed":
				problems.append(f"{ref} has no passed final inspection")
	if not lines:
		problems.append("Load at least one opening")
	return problems


def install_problems(openings, ordered, delivered, busy):
	"""Reasons openings cannot go on an installation job. busy: openings already on an open job."""
	problems, seen = [], set()
	for o in openings:
		key, ref = o.get("project_opening"), o.get("opening_ref") or o.get("project_opening")
		if key in seen:
			problems.append(f"{ref} is on the job twice")
			continue
		seen.add(key)
		if key not in ordered:
			problems.append(f"{ref} is not an opening of this order")
		elif int(delivered.get(key, 0) or 0) < int(ordered[key] or 0):
			problems.append(f"{ref} has not been fully delivered ({int(delivered.get(key, 0) or 0)} of {int(ordered[key] or 0)})")
		elif key in busy:
			problems.append(f"{ref} is already on installation job {busy[key]}")
	if not openings:
		problems.append("Add at least one opening")
	return problems


def install_progress(openings):
	total = sum(max(int(o.get("quantity") or 0), 0) for o in openings)
	if not total:
		return 0.0
	return round(sum(max(int(o.get("quantity") or 0), 0) * INSTALL_WEIGHT.get(o.get("status"), 0.0) for o in openings) / total, 2)


def job_status(current, openings, open_snags):
	"""Completed and Cancelled stay; otherwise the status follows the openings and the snags."""
	if current in DONE_JOB:
		return current
	states = [o.get("status") or "Pending" for o in openings]
	if states and all(s == "Installed" for s in states):
		return "Snagging" if open_snags else "Handover Pending"
	if any(s != "Pending" for s in states):
		return "In Progress"
	return "Scheduled"


def handover_problem(openings, open_snags):
	if not openings or any((o.get("status") or "Pending") != "Installed" for o in openings):
		return "Every opening must be installed before handover"
	if open_snags:
		return f"{open_snags} snag(s) are still open"
	return None


def snag_step_problem(old, new):
	"""Open -> Fixed -> Closed; a closed snag is final; Fixed can be reopened by the supervisor."""
	allowed = {("Open", "Fixed"), ("Fixed", "Closed"), ("Fixed", "Open"), ("Open", "Closed")}
	if (old, new) in allowed:
		return None
	return f"A snag cannot go from {old} to {new}"
