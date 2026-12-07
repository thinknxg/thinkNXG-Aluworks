"""Opening-wise traceability rules (framework-free).

An opening's life is a fixed list of steps. Each step is Done, Failed, Active (started, not finished) or Pending.
"""

STEPS = (
	("enquiry", "Enquiry"),
	("configuration", "Configuration"),
	("quotation", "Quotation"),
	("order", "Sales Order"),
	("production", "Production"),
	("fabrication_qc", "Fabrication inspection"),
	("final_qc", "Final inspection"),
	("dispatch", "Dispatch and delivery"),
	("installation", "Installation"),
	("warranty", "Warranty"),
)


def _i(v):
	try:
		return int(v or 0)
	except (TypeError, ValueError):
		return 0


def _qc(status):
	if status == "Passed":
		return "Done", "Passed"
	if status == "Failed":
		return "Failed", "Failed, needs rework"
	return "Pending", ""


def step_states(f):
	"""{key: (state, detail)} for the facts of one opening."""
	s = {}
	s["enquiry"] = ("Done", f.get("enquiry_status") or "") if f.get("enquiry") else ("Pending", "")
	cfg = f.get("configuration_status")
	s["configuration"] = ("Done", "Approved") if cfg == "Approved" else (("Active", cfg) if cfg else ("Pending", ""))
	q = f.get("quotation_status")
	if not f.get("quotation"):
		s["quotation"] = ("Pending", "")
	elif q == "Accepted":
		s["quotation"] = ("Done", "Accepted")
	elif q in ("Rejected", "Expired"):
		s["quotation"] = ("Failed", q)
	else:
		s["quotation"] = ("Active", q or "")
	s["order"] = ("Done", "") if f.get("sales_order") else ("Pending", "")
	stage = f.get("stage")
	if not f.get("production_order"):
		s["production"] = ("Pending", "")
	elif stage == "Ready":
		s["production"] = ("Done", "Ready")
	else:
		s["production"] = ("Active", stage or "Pending")
	s["fabrication_qc"] = _qc(f.get("fabrication_qc"))
	s["final_qc"] = _qc(f.get("final_qc"))
	ordered, sent, got = _i(f.get("ordered")), _i(f.get("dispatched")), _i(f.get("delivered"))
	if ordered and got >= ordered:
		s["dispatch"] = ("Done", f"{got} of {ordered} delivered")
	elif sent or got:
		s["dispatch"] = ("Active", f"{got} delivered, {sent} sent of {ordered}")
	else:
		s["dispatch"] = ("Pending", "")
	inst = f.get("install_status")
	if inst == "Installed":
		s["installation"] = ("Done", "Installed")
	elif inst:
		s["installation"] = ("Active", inst)
	else:
		s["installation"] = ("Pending", "")
	w = f.get("warranty_status")
	if w == "Void":
		s["warranty"] = ("Failed", "Void")
	elif w:
		s["warranty"] = ("Done", w)
	else:
		s["warranty"] = ("Pending", "")
	return s


def build_steps(f):
	"""The ordered steps with state, detail and the document that proves them."""
	states = step_states(f)
	refs = {
		"enquiry": ("NXG Enquiry", f.get("enquiry")), "configuration": ("NXG Product Configuration", f.get("configuration")),
		"quotation": ("NXG Quotation", f.get("quotation")), "order": ("Sales Order", f.get("sales_order")),
		"production": ("NXG Production Order", f.get("production_order")), "fabrication_qc": ("NXG QC Inspection", f.get("fabrication_qc_ref")),
		"final_qc": ("NXG QC Inspection", f.get("final_qc_ref")), "dispatch": ("NXG Dispatch Note", f.get("dispatch_ref")),
		"installation": ("NXG Installation Job", f.get("install_job")), "warranty": ("NXG Warranty", f.get("warranty")),
	}
	out = []
	for key, label in STEPS:
		state, detail = states[key]
		dt, name = refs[key]
		out.append({"key": key, "label": label, "state": state, "detail": detail, "doctype": dt if name else None, "name": name})
	return out


def waiting_at(steps):
	"""The first step that is not Done (a Failed one counts), or 'Complete'."""
	for st in steps:
		if st["state"] != "Done":
			return st["label"] + (" (failed)" if st["state"] == "Failed" else "")
	return "Complete"


def progress_percent(steps):
	return round(100.0 * sum(1 for s in steps if s["state"] == "Done") / len(steps), 1) if steps else 0.0
