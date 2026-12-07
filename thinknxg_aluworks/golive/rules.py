"""Go-live checks (framework-free). Facts in, a list of Pass, Warn and Fail results out.

Fail: something that stops a stage of the flow working. Warn: it will work, but the result will be thin or wrong.
"""

PASS, WARN, FAIL = "Pass", "Warn", "Fail"


def _r(group, label, level, detail=""):
	return {"group": group, "label": label, "level": level, "detail": detail}


def _count(group, label, n, what, level_if_missing=FAIL):
	return _r(group, label, PASS if n else level_if_missing, f"{n} {what}" if n else f"No {what}")


def evaluate(f):
	r = []
	# masters
	r.append(_count("Masters", "Product systems", f.get("product_systems", 0), "product systems"))
	r.append(_count("Masters", "Profiles", f.get("profiles", 0), "profiles"))
	r.append(_count("Masters", "Layout templates", f.get("layout_templates", 0), "layout templates"))
	r.append(_count("Masters", "Colours and finishes", f.get("colours", 0), "colours and finishes", WARN))
	r.append(_count("Masters", "Calculation rules", f.get("calculation_rules", 0), "calculation rules"))
	r.append(_count("Costing", "Submitted cost sheets", f.get("cost_sheets", 0), "submitted cost sheets"))
	# stock links
	for key, label, what in (("profiles_no_item", "Profiles linked to a stock Item", "profiles"), ("hardware_no_item", "Hardware linked to a stock Item", "hardware items"),
							 ("glass_no_item", "Glass linked to a stock Item", "glass specifications")):
		n = f.get(key, 0)
		r.append(_r("Stock links", label, PASS if not n else WARN, "All linked" if not n else f"{n} {what} have no Item, so procurement and stock issue skip them"))
	n = f.get("profiles_no_bar", 0)
	r.append(_r("Stock links", "Profiles with a standard bar length", PASS if not n else WARN, "All set" if not n else f"{n} profiles have no bar length; cutting plans use 6000 mm for them"))
	# quality
	qc = f.get("qc_templates") or {}
	for stage, setting in (("Fabrication", "require_fabrication_qc"), ("Final", "require_final_qc")):
		have = qc.get(stage, 0)
		needed = bool(f.get(setting, True))
		level = PASS if have else (FAIL if needed else WARN)
		r.append(_r("Quality", f"{stage} QC template", level, f"{have} template(s)" if have else ("None, and the gate is on, so openings will be blocked" if needed else "None")))
	# service
	r.append(_count("Service", "Warranty terms", f.get("warranty_terms", 0), "warranty terms", WARN))
	r.append(_r("Service", "Item for chargeable service", PASS if f.get("service_item") else WARN, "Set" if f.get("service_item") else "Not set in Aluworks Settings"))
	# companies
	companies = f.get("companies") or []
	if not companies:
		r.append(_r("Companies", "Companies", FAIL, "No Company"))
	for c in companies:
		name = c.get("name")
		if c.get("has_profile"):
			r.append(_r("Companies", f"{name}: Tax Profile", PASS, c.get("country") or ""))
			if (c.get("scheme") or "None") != "None" and not c.get("tax_id"):
				r.append(_r("Companies", f"{name}: tax number", WARN, "The e-invoice scheme needs the company's tax number"))
			elif c.get("tax_id"):
				r.append(_r("Companies", f"{name}: tax number", PASS, "Set"))
		else:
			r.append(_r("Companies", f"{name}: Tax Profile", FAIL, "No Tax Profile. Create one and run Set Up VAT Templates."))
		if not c.get("has_default_template"):
			r.append(_r("Companies", f"{name}: default sales tax template", WARN, "None, so quotations carry no VAT until one is chosen"))
		if not c.get("has_warehouse"):
			r.append(_r("Companies", f"{name}: warehouse", WARN, "No warehouse, so stock planning has nothing to check"))
	# people
	empty = f.get("roles_without_users") or []
	r.append(_r("People", "Every Aluworks role has a user", PASS if not empty else WARN, "All roles used" if not empty else "No user holds: " + ", ".join(empty)))
	return r


def summarise(results):
	counts = {PASS: 0, WARN: 0, FAIL: 0}
	for x in results:
		counts[x["level"]] += 1
	return {"pass": counts[PASS], "warn": counts[WARN], "fail": counts[FAIL], "ready": counts[FAIL] == 0}
