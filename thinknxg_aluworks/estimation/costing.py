"""Estimate costing engine (framework-free).

Everything here works on plain dicts. `costing/service.py` loads the data from the database and calls
`build_estimate`; the controllers and tests never need a bench to exercise the arithmetic.

Money is held in the estimate's company currency. Cost sheet rates are in the sheet's currency and are
converted once, up front (`index_rates`), so every later figure is already in company currency.

Quantity rules
  Profile	cut length (sum of qty x length) x (1 + wastage %), priced per metre or per kg of weight.
  Glass	  sum of qty x area x (1 + glass wastage %), priced per m2, rate by the configuration's glass specification.
  Hardware   sum of qty, priced each.   Accessory: sum of qty per item, priced each.
  Finish	 the gross profile quantity that is finished (see `finish_applies`), priced per kg or per metre.
Cost build-up per unit
  direct   = material + fabrication + installation
  overhead = direct x overhead %
  cost	 = direct + overhead
  margin   = cost x margin %			(a markup on cost)
  selling  = cost + margin
A line without a rate is *unpriced*: it costs nothing, is reported, and keeps the estimate in Draft.
"""

from collections import defaultdict

KIND_ORDER = ("Profile", "Finish", "Glass", "Hardware", "Accessory", "Other")
RATE_FIELD = {"Profile": "profile", "Hardware": "hardware", "Glass": "glass_specification", "Accessory": "item", "Profile Technology": "technology"}
RATE_LABEL = {"Profile": "Profile", "Hardware": "Hardware", "Glass": "Glass", "Accessory": "Accessory item", "Profile Technology": "Material technology"}
BASES = {"Profile": ("Per Metre", "Per Kg"), "Glass": ("Per m2",), "Hardware": ("Each",), "Accessory": ("Each",), "Profile Technology": ("Per Metre", "Per Kg")}
FINISH_BASES = ("Per Kg", "Per Metre")
UNIT = {"Per Metre": "m", "Per Kg": "kg", "Per m2": "m2", "Each": "nos"}
PROCESS_TECHNOLOGIES = ("All", "Aluminium", "uPVC", "Wood")
PROCESS_FIELDS = (
	"fabrication_per_sqm", "fabrication_per_opening", "installation_per_sqm", "installation_per_opening",
	"labour_per_sqm", "labour_per_opening", "transport_per_sqm", "transport_per_opening",
)
CHARGE_KINDS = ("Fabrication", "Labour", "Installation", "Transport")
NO_FINISH_ROLES = ("Gasket", "Reinforcement")
MONEY_DP = 3


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def money(v):
	return round(_flt(v), MONEY_DP)


# ---------------------------------------------------------------- cost sheet
def cost_sheet_errors(sheet):
	"""Problems that make a cost sheet unusable. `sheet` has rates, finish_rates, process_rates and the headers."""
	errors = []
	for key, label in (("sheet_name", "Sheet name"), ("company", "Company"), ("currency", "Rate currency"), ("valid_from", "Valid from")):
		if not sheet.get(key):
			errors.append(f"{label} is required")
	for key, label, high in (("overhead_percent", "Overhead %", 1000), ("margin_percent", "Margin %", 1000), ("glass_wastage_percent", "Glass wastage %", 100), ("contingency_percent", "Contingency %", 1000)):
		v = _flt(sheet.get(key))
		if v < 0 or v > high:
			errors.append(f"{label} must be between 0 and {high}")
	seen = set()
	for i, r in enumerate(sheet.get("rates") or [], 1):
		kind = r.get("rate_for")
		field = RATE_FIELD.get(kind)
		if not field:
			errors.append(f"Rate row {i}: choose what the rate is for")
			continue
		ref = r.get(field)
		if not ref:
			errors.append(f"Rate row {i}: {RATE_LABEL[kind]} is required")
			continue
		others = [RATE_LABEL[k] for k, f in RATE_FIELD.items() if f != field and r.get(f)]
		if others:
			errors.append(f"Rate row {i}: a {kind.lower()} rate must not also name a {', '.join(others).lower()}")
		if r.get("rate_basis") not in BASES[kind]:
			errors.append(f"Rate row {i}: a {kind.lower()} rate is {' or '.join(BASES[kind]).lower()}, not {r.get('rate_basis') or 'blank'}")
		if _flt(r.get("rate")) <= 0:
			errors.append(f"Rate row {i}: the rate must be greater than zero (delete the row if the item is free)")
		if (kind, ref) in seen:
			errors.append(f"Rate row {i}: {ref} already has a rate on this sheet")
		seen.add((kind, ref))
	seen = set()
	for i, r in enumerate(sheet.get("finish_rates") or [], 1):
		if not r.get("colour_finish"):
			errors.append(f"Finish rate row {i}: finish is required")
			continue
		if r.get("rate_basis") not in FINISH_BASES:
			errors.append(f"Finish rate row {i}: basis must be per kg or per metre")
		if _flt(r.get("rate")) <= 0:
			errors.append(f"Finish rate row {i}: the rate must be greater than zero")
		key = (r["colour_finish"], r.get("profile_role") or "")
		if key in seen:
			errors.append(f"Finish rate row {i}: {r['colour_finish']} already has a rate for {key[1] or 'all profile types'} on this sheet")
		seen.add(key)
	seen = set()
	for i, r in enumerate(sheet.get("process_rates") or [], 1):
		tech = r.get("technology")
		if tech not in PROCESS_TECHNOLOGIES:
			errors.append(f"Conversion rate row {i}: choose a technology")
			continue
		if tech in seen:
			errors.append(f"Conversion rate row {i}: {tech} already has a row")
		seen.add(tech)
		for f in PROCESS_FIELDS:
			if _flt(r.get(f)) < 0:
				errors.append(f"Conversion rate row {i}: rates cannot be negative")
				break
	return errors


def index_rates(sheet, conversion_rate):
	"""Look-up tables with every rate converted to company currency (rate x conversion_rate)."""
	c = _flt(conversion_rate)
	rates = {}
	for r in sheet.get("rates") or []:
		field = RATE_FIELD.get(r.get("rate_for"))
		if field and r.get(field):
			rates[(r["rate_for"], r[field])] = {"rate": _flt(r.get("rate")) * c, "basis": r.get("rate_basis"), "override": bool(r.get("override"))}
	# keyed (finish, profile type); a blank profile type is the rate for every profile type of that finish
	finish = {(r["colour_finish"], r.get("profile_role") or ""): {"rate": _flt(r.get("rate")) * c, "basis": r.get("rate_basis")}
			  for r in sheet.get("finish_rates") or [] if r.get("colour_finish")}
	process = {}
	for r in sheet.get("process_rates") or []:
		process[r.get("technology")] = {
			k: _flt(r.get(k)) * c for k in PROCESS_FIELDS
		}
	return {"rates": rates, "finish": finish, "sheet": sheet.get("name"), "process": process, "glass_wastage": _flt(sheet.get("glass_wastage_percent")), "contingency": _flt(sheet.get("contingency_percent"))}


def pick_process(process, technology):
	return process.get(technology) or process.get("All")


# ---------------------------------------------------------------- project rates (overrides on one estimate)
def override_key(row):
	"""(rate_for, item) of a rate override row, or None when the row names nothing."""
	field = RATE_FIELD.get(row.get("rate_for"))
	return (row["rate_for"], row[field]) if field and row.get(field) else None


def project_rate_errors(overrides, opening_rates, labour_per_opening=0, transport_per_opening=0, labour_quantity=0, transport_quantity=0):
	"""Problems in the project rates of an estimate: negative figures, a row naming nothing, the same rate or series twice."""
	errors, seen = [], set()
	for i, r in enumerate(overrides or [], 1):
		key = override_key(r)
		if not key:
			errors.append(f"Rate override row {i}: choose the {RATE_LABEL.get(r.get('rate_for'), 'item').lower()}")
		elif key in seen:
			errors.append(f"Rate override row {i}: {key[1]} is overridden twice")
		else:
			seen.add(key)
		if _flt(r.get("rate")) < 0:
			errors.append(f"Rate override row {i}: the rate cannot be negative")
	seen = set()
	for i, r in enumerate(opening_rates or [], 1):
		series = (r.get("opening_series") or "").strip()
		key = r.get("project_opening") or series
		if not key:
			errors.append(f"Opening rate row {i}: enter the opening series")
		elif key in seen:
			errors.append(f"Opening rate row {i}: {r.get('opening_ref') or key} appears twice")
		seen.add(key)
		if any(_flt(r.get(k)) < 0 for k in ("labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening")):
			errors.append(f"Opening rate row {i}: quantities and rates cannot be negative")
	if any(_flt(v) < 0 for v in (labour_per_opening, transport_per_opening, labour_quantity, transport_quantity)):
		errors.append("Labour and transport quantities and rates cannot be negative")
	return errors


def apply_rate_overrides(sheet, overrides):
	"""A copy of the cost sheet with the estimate's rate overrides applied. The sheet itself is never changed.
	An override replaces the rate (and the basis when it gives one) of the same item; an item the sheet does not price is added."""
	rows = [dict(r) for r in sheet.get("rates") or []]
	index = {override_key(r): n for n, r in enumerate(rows) if override_key(r)}
	for o in overrides or []:
		key = override_key(o)
		if not key:
			continue
		if key in index:
			row = rows[index[key]]
			row["override"] = True
			row["rate"] = _flt(o.get("rate"))
			if o.get("rate_basis"):
				row["rate_basis"] = o["rate_basis"]
		else:
			row = {"rate_for": o["rate_for"], RATE_FIELD[o["rate_for"]]: key[1], "rate": _flt(o.get("rate")), "rate_basis": o.get("rate_basis") or BASES[o["rate_for"]][0], "override": True}
			index[key] = len(rows)
			rows.append(row)
	return {**sheet, "rates": rows}


def default_lump_rates(process, technologies):
	"""The cost sheet's default Labour per Opening and Transport per Opening (cost sheet currency, unconverted) for an estimate:
	the row of its technology when every opening has the same one, otherwise the row for All."""
	techs = {t for t in technologies if t}
	row = pick_process(process, next(iter(techs))) if len(techs) == 1 else process.get("All")
	row = row or {}
	return {"labour_per_opening": _flt(row.get("labour_per_opening")), "transport_per_opening": _flt(row.get("transport_per_opening"))}


def lump_plan(units, labour, transport, opening_rates, conversion):
	"""Spread the estimate's labour and transport over its openings.

	units: [{key, series, quantity, area_sqm}] (every costed opening). labour / transport: {"quantity", "rate"} for the whole estimate
	(rates in cost sheet currency); opening_rates: [{opening_series, labour_quantity, labour_per_opening, transport_quantity, transport_per_opening}].
	Labour Rate = Labour Quantity x Labour per Opening; Transport Amount = Transport Quantity x Transport per Opening. An opening's own row
	(project_opening) replaces the estimate's values for that opening; a row of an older estimate that names only a series does the same for
	the openings of that series that have no row of their own. Labour is spread over the units of its group, transport over their area (units when
	there is no area). Returns ({key: {"labour": per unit amount, "transport": per unit amount}}, {"labour_rate", "transport_rate", "unmatched"}).
	"""
	by_opening = {r["project_opening"]: r for r in opening_rates or [] if r.get("project_opening")}
	rows = {(r.get("opening_series") or "").strip(): r for r in opening_rates or [] if not r.get("project_opening") and (r.get("opening_series") or "").strip()}
	plan = {u["key"]: {} for u in units}
	totals = {"labour_rate": 0.0, "transport_rate": 0.0, "unmatched": [r for r in rows if r not in {u["series"] for u in units}]}
	for kind, head, qty_key, rate_key, weight in (
		("labour", labour, "labour_quantity", "labour_per_opening", lambda u: u["quantity"]),
		("transport", transport, "transport_quantity", "transport_per_opening", lambda u: u["area_sqm"] * u["quantity"]),
	):
		groups = {}
		for u in units:
			own, row = by_opening.get(u["key"]), rows.get(u["series"])
			if own and _flt(own.get(qty_key)) > 0:  # the opening's own row: its quantity x its rate is the amount of this opening alone
				groups[("opening", u["key"])] = (_flt(own.get(qty_key)) * _flt(own.get(rate_key)), [u])
			elif row and _flt(row.get(qty_key)) > 0:
				groups.setdefault(u["series"], (_flt(row.get(qty_key)) * _flt(row.get(rate_key)), []))[1].append(u)
			elif _flt(head.get("quantity")) > 0:
				groups.setdefault("", (_flt(head.get("quantity")) * _flt(head.get("rate")), []))[1].append(u)
		for total, members in groups.values():
			total *= conversion
			totals[kind + "_rate"] += total
			weights = [weight(u) for u in members]
			if sum(weights) <= 0:
				weights = [u["quantity"] for u in members]
			if sum(weights) <= 0:
				continue
			per_weight = total / sum(weights)
			for u, w in zip(members, weights):
				plan[u["key"]][kind] = per_weight * w / u["quantity"] if u["quantity"] else 0.0
	totals["labour_rate"], totals["transport_rate"] = money(totals["labour_rate"]), money(totals["transport_rate"])
	return plan, totals


RATE_KEYS = ("labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening")


def opening_rate_amounts(row):
	"""Labour Rate = Labour Quantity x Labour per Opening; Transport Amount = Transport Quantity x Transport per Opening (cost sheet currency)."""
	row["labour_rate"] = money(_flt(row.get("labour_quantity")) * _flt(row.get("labour_per_opening")))
	row["transport_amount"] = money(_flt(row.get("transport_quantity")) * _flt(row.get("transport_per_opening")))
	return row


def sync_opening_rate_rows(defaults, rows, shared, shared_default, shared_before=None, before_rows=None, sheet_changed=False, bulk=False):
	"""The Opening Rates table: one row for every opening, in the order of the openings.

	defaults: [{project_opening, opening_ref, opening_series, labour_per_opening, transport_per_opening}] - what the cost sheet pays for each
	opening (its technology's row). rows: the table as it is. shared: the estimate's own Labour / Transport per Opening; shared_default: what the
	cost sheet gives the estimate; shared_before: the estimate's own rates when it was last saved; before_rows: the table as last saved
	(None for a new estimate); sheet_changed: the cost sheet was changed; bulk: the rows were just set by Apply Rates.

	A new row starts from the shared rates when the user changed them, otherwise from the cost sheet. Quantities and rates the user entered stay.
	A row the user changed by hand is marked individual and no shared change touches it. Any other row follows the cost sheet when the sheet
	changes, and follows the shared rate when that changes (when it still had the old shared rate). Rows of closed openings are dropped; rows
	that name only a series (older estimates) are kept as they are. Returns the new rows.
	"""
	shared_set = any(_flt(shared.get(k)) != _flt(shared_default.get(k)) for k in ("labour_per_opening", "transport_per_opening"))
	rate_pairs = (("labour_per_opening", "labour_per_opening"), ("transport_per_opening", "transport_per_opening"))
	target = lambda d, k: _flt(shared.get(k)) if shared_set else _flt(d.get(k))
	own = {r["project_opening"]: r for r in rows if r.get("project_opening")}
	saved = {r["project_opening"]: r for r in before_rows or [] if r.get("project_opening")}
	result = []
	for d in defaults:
		name = d["project_opening"]
		row = dict(own.get(name) or {})
		known = bool(row)
		row.update(project_opening=name, opening_ref=d.get("opening_ref"), opening_series=d.get("opening_series"))
		for k in RATE_KEYS:
			row[k] = _flt(row.get(k))
		if not known:
			row.update(labour_per_opening=target(d, "labour_per_opening"), transport_per_opening=target(d, "transport_per_opening"), individual=0)
		else:
			old = saved.get(name)
			typed = False
			if not bulk:
				def follows_shared(k):
					# the form already moved this rate with the shared rate: not typed for the opening
					return bool(shared_before and k.endswith("_per_opening") and _flt(shared.get(k)) != _flt(shared_before.get(k))
								and _flt(old.get(k)) == _flt(shared_before.get(k)) and row[k] == _flt(shared.get(k)))

				typed = any(row[k] != _flt(old.get(k)) and not follows_shared(k) for k in RATE_KEYS) if old else (
					row["labour_quantity"] > 0 or row["transport_quantity"] > 0
					or any(row[k] != target(d, k) for k, _ in rate_pairs))
			if typed:
				row["individual"] = 1
			if not _flt(row.get("individual")):
				for k, key in rate_pairs:
					if sheet_changed:
						row[k] = target(d, key)
					elif shared_before and _flt(shared.get(key)) != _flt(shared_before.get(key)) and row[k] == _flt(shared_before.get(key)):
						row[k] = _flt(shared.get(key))
			row["individual"] = 1 if _flt(row.get("individual")) else 0
		result.append(opening_rate_amounts(row))
	result.extend(opening_rate_amounts(dict(r)) for r in rows if not r.get("project_opening"))
	return result


def apply_shared_opening_rates(rows, scope, values, series=None, openings=None, overwrite=False):
	"""Set the same quantity / rate on several openings at once. `scope`: "All Openings", "Series" (the series given) or "Selected Openings"
	(the opening names given). `values` holds only what is to be applied: any of labour_quantity, labour_per_opening, transport_quantity,
	transport_per_opening. A row set by hand (individual) is left alone unless `overwrite`; an overwritten row is a shared row again.
	Returns (rows, applied, skipped_individual)."""
	if scope not in ("All Openings", "Series", "Selected Openings"):
		raise ValueError("Apply to all openings, a series or selected openings")
	values = {k: _flt(v) for k, v in (values or {}).items() if k in RATE_KEYS and v not in (None, "")}
	if not values:
		raise ValueError("Enter at least one quantity or rate to apply")
	if any(v < 0 for v in values.values()):
		raise ValueError("Quantities and rates cannot be negative")
	chosen = set(openings or [])
	if scope == "Series" and not (series or "").strip():
		raise ValueError("Choose the series")
	if scope == "Selected Openings" and not chosen:
		raise ValueError("Select the openings")
	applied = skipped = 0
	out = []
	for r in rows:
		row = dict(r)
		hit = row.get("project_opening") and (
			scope == "All Openings" or (scope == "Series" and (row.get("opening_series") or "").strip() == series.strip())
			or (scope == "Selected Openings" and row["project_opening"] in chosen))
		if hit:
			if _flt(row.get("individual")) and not overwrite:
				skipped += 1
			else:
				row.update(values)
				row["individual"] = 0
				applied += 1
		out.append(opening_rate_amounts(row))
	return out, applied, skipped


def profile_rate(rates, profile, technology):
	"""The rate of a profile. Priority: a rate on the estimate for this profile; else the rate for its material technology (the cost
	sheet's, or the estimate's own); else the cost sheet's rate for the profile. None when none of them exists."""
	own = rates.get(("Profile", profile))
	if own and own.get("override"):
		return own
	return (rates.get(("Profile Technology", technology)) or own) if technology else own


# ---------------------------------------------------------------- materials of one configuration
def _line(kind, key, **kw):
	base = {
		"material_kind": kind, "key": (kind, key), "profile": None, "hardware": None, "glass_specification": None, "item": None,
		"seq": 0, "colour_finish": None, "finish_type": None, "finish_rate": None, "finish_basis": None, "finish_rate_source": None,
		"description": "", "unit_basis": "", "net_quantity": 0.0, "wastage_percent": 0.0, "quantity": 0.0,
		"gross_length_m": 0.0, "rate": 0.0, "amount": 0.0, "priced": 1, "note": "",
	}
	base.update(kw)
	return base


def _describe(rec, code_key, fallback):
	rec = rec or {}
	text = " ".join(x for x in (rec.get(code_key), rec.get("description")) if x)
	return text or fallback


def finish_rate_for(finish_rates, finish, role):
	"""The rate of a finish on a profile of this type: the row for the type if there is one, else the row for all types."""
	return finish_rates.get((finish, role or "")) or finish_rates.get((finish, ""))


BULK_MODES = ("Set Rate", "Increase by %", "Decrease by %", "Reset to Default Rate", "Add Missing")


def default_finish_rows(finishes):
	"""One all-profile-types row for every finish that has a default rate. `finishes` is {name: {finish_type, default_rate, default_rate_basis}}.
	Mill finish needs no coating, so it never gets a row."""
	rows = []
	for name in sorted(finishes):
		f = finishes[name]
		if f.get("finish_type") == "Mill Finish" or _flt(f.get("default_rate")) <= 0:
			continue
		rows.append({"colour_finish": name, "finish_type": f.get("finish_type"), "profile_role": "",
					 "rate_basis": f.get("default_rate_basis") or "Per Kg", "rate": round(_flt(f["default_rate"]), 4)})
	return rows


def bulk_change_finish_rates(rows, finishes, mode, value=0, finish_type=None, profile_role=None, rate_basis=None, add_missing=False):
	"""Change finish rate rows in bulk. Returns (rows, {"changed": n, "added": n}).

	A blank finish type or profile type does not filter: the change applies to every finish type / every row. With a profile type and
	`add_missing`, a row for that profile type is first created for each finish of the chosen type that has none, starting from its
	all-types rate (or the finish's default rate). `finishes` is {name: {finish_type, default_rate, default_rate_basis}}.
	"""
	if mode not in BULK_MODES:
		raise ValueError(f"Unknown action {mode}")
	value = _flt(value)
	if mode == "Set Rate" and value <= 0:
		raise ValueError("The rate must be greater than zero")
	if mode in ("Increase by %", "Decrease by %") and value <= 0:
		raise ValueError("The percentage must be greater than zero")
	if mode == "Decrease by %" and value >= 100:
		raise ValueError("A rate cannot be decreased by 100% or more")
	if rate_basis and rate_basis not in FINISH_BASES:
		raise ValueError("The basis must be per kg or per metre")
	out = [{"colour_finish": r["colour_finish"], "profile_role": r.get("profile_role") or "", "rate_basis": r.get("rate_basis") or "Per Kg",
			"rate": _flt(r.get("rate")), "finish_type": (finishes.get(r["colour_finish"]) or {}).get("finish_type") or r.get("finish_type")}
		   for r in rows or [] if r.get("colour_finish")]
	index = {(r["colour_finish"], r["profile_role"]): r for r in out}
	added = 0
	if add_missing or mode == "Add Missing":
		for name, row in ((r["colour_finish"], r) for r in default_finish_rows(finishes)):
			if finish_type and row["finish_type"] != finish_type:
				continue
			if (name, "") not in index:
				new = dict(row)
				out.append(new)
				index[(name, "")] = new
				added += 1
			if profile_role and (name, profile_role) not in index:
				base = index[(name, "")]
				new = {"colour_finish": name, "finish_type": row["finish_type"], "profile_role": profile_role, "rate_basis": base["rate_basis"], "rate": base["rate"]}
				out.append(new)
				index[(name, profile_role)] = new
				added += 1
	changed = 0
	if mode != "Add Missing":
		for r in out:
			if (finish_type and r["finish_type"] != finish_type) or (profile_role and r["profile_role"] != profile_role):
				continue
			before = (r["rate"], r["rate_basis"])
			if mode == "Set Rate":
				r["rate"] = value
			elif mode == "Increase by %":
				r["rate"] = round(r["rate"] * (1 + value / 100.0), 4)
			elif mode == "Decrease by %":
				r["rate"] = round(r["rate"] * (1 - value / 100.0), 4)
			else:
				default = finishes.get(r["colour_finish"]) or {}
				if _flt(default.get("default_rate")) <= 0:
					continue
				r["rate"], r["rate_basis"] = round(_flt(default["default_rate"]), 4), default.get("default_rate_basis") or "Per Kg"
			if rate_basis and mode != "Reset to Default Rate":
				r["rate_basis"] = rate_basis
			changed += (r["rate"], r["rate_basis"]) != before
	out.sort(key=lambda r: (r["finish_type"] or "", r["colour_finish"], r["profile_role"]))
	return out, {"changed": changed, "added": added}


FINISH_COMPONENT_KEYS = ("colour_finish", "finish_type", "finish_rate", "finish_basis", "finish_rate_source")


def component_finish(finish, finish_type, own_finish, role, finish_rates, sheet=None, types=None):
	"""What the Components table of a configuration shows against one profile row.

	`finish` is the configuration's colour or finish, `own_finish` the finish the profile itself carries, `finish_rates` the cost sheet's
	{(finish, profile type): {"rate", "basis"}} as entered (in the sheet's currency). A profile with no finish at all, and a gasket or steel
	reinforcement, show nothing. The row is found exactly as the estimate finds it, so the two always agree."""
	blank = {k: None for k in FINISH_COMPONENT_KEYS}
	if own_finish:
		return {**blank, "colour_finish": own_finish, "finish_type": (types or {}).get(own_finish), "finish_rate_source": "Profile has its own finish, not charged"}
	if not finish or role in NO_FINISH_ROLES:
		return blank
	out = {**blank, "colour_finish": finish, "finish_type": finish_type}
	if finish_type == "Mill Finish":
		return {**out, "finish_rate": 0.0, "finish_rate_source": "Mill finish, no coating charge"}
	if not sheet:
		return {**out, "finish_rate_source": "No cost sheet found for the company"}
	found = finish_rate_for(finish_rates, finish, role)
	if not found:
		return {**out, "finish_rate_source": f"No finish rate on {sheet}"}
	typed = (finish, role or "") in finish_rates
	return {**out, "finish_rate": _flt(found["rate"]), "finish_basis": found["basis"], "finish_rate_source": f"{sheet}: " + (role if typed else "all profile types")}


def finish_applies(profile_rec, role, finish, finish_rec):
	"""A finish is charged on a profile when the configuration has one, the profile does not already carry its own
	finish, and the profile role is one that is coated (not gaskets or steel reinforcement)."""
	if not finish or (profile_rec or {}).get("colour_finish"):
		return False
	return (role or (profile_rec or {}).get("profile_role")) not in NO_FINISH_ROLES


def opening_materials(components, cfg, catalog, rates, profile_wastage):
	"""Priced material lines for ONE unit of a configuration. Returns (lines, warnings)."""
	warnings = []
	metres, roles = defaultdict(float), {}
	glass_area, hardware, accessories, loose = 0.0, defaultdict(float), defaultdict(float), []
	first = {}  # (kind, ref) -> position of the first Components row that uses it; the estimate lists materials in that order
	for pos, c in enumerate(components or []):
		kind, qty = c.get("component_kind"), _flt(c.get("qty"))
		ref = {"Profile": c.get("profile"), "Hardware": c.get("hardware"), "Accessory": c.get("item"), "Glass": "glass"}.get(kind)
		if not ref:
			loose.append((c.get("description") or c.get("element") or kind or "component", pos))
			continue
		first.setdefault((kind, ref), pos)
		if kind == "Profile":
			metres[ref] += qty * _flt(c.get("length_mm")) / 1000.0
			roles.setdefault(ref, c.get("profile_role"))
		elif kind == "Glass":
			glass_area += qty * _flt(c.get("area_sqm"))
		elif kind == "Hardware":
			hardware[ref] += qty
		else:
			accessories[ref] += qty
	lines = []
	profiles = catalog.get("profiles") or {}
	finish = cfg.get("colour_finish")
	types = {k: (v or {}).get("finish_type") for k, v in (catalog.get("finishes") or {}).items()}
	finish_type = types.get(finish)
	has_finish_rates = bool(finish) and any(k[0] == finish for k in rates["finish"])
	groups = {}  # profile type (or "" for all types) -> what is coated at that rate
	unrated = []

	for name, net_m in sorted(metres.items()):
		rec = profiles.get(name) or {}
		desc = _describe(rec, "profile_code", name)
		gross_m = net_m * (1 + profile_wastage / 100.0)
		weight = _flt(rec.get("weight_per_metre_kg"))
		rate = profile_rate(rates["rates"], name, rec.get("material_technology"))
		line = _line("Profile", name, profile=name, description=desc, wastage_percent=profile_wastage, gross_length_m=gross_m, seq=first[("Profile", name)])
		if rate is None:
			line.update(priced=0, unit_basis="m", net_quantity=net_m, quantity=gross_m, note=f"No rate on the cost sheet for {desc}")
		elif rate["basis"] == "Per Kg":
			if weight <= 0:
				line.update(priced=0, unit_basis="kg", note=f"{desc} has no weight per metre, so a per kg rate cannot be applied")
			else:
				line.update(unit_basis="kg", net_quantity=net_m * weight, quantity=gross_m * weight, rate=rate["rate"])
		else:
			line.update(unit_basis="m", net_quantity=net_m, quantity=gross_m, rate=rate["rate"])
		line["amount"] = line["quantity"] * line["rate"] if line["priced"] else 0.0
		# the finish and finish rate of this profile row, found exactly as the configuration's Components table finds them
		role = roles.get(name) or rec.get("profile_role") or ""
		info = component_finish(finish, finish_type, rec.get("colour_finish"), role, rates["finish"], rates.get("sheet") or "the cost sheet", types)
		if info["colour_finish"]:
			line.update(info)
			line["key"] = ("Profile", f"{name}|{info['colour_finish']}")
		lines.append(line)
		if finish and finish_applies(rec, roles.get(name), finish, finish_type):
			fr = finish_rate_for(rates["finish"], finish, role)
			if fr is None:
				unrated.append(role or desc)
				continue
			g = groups.setdefault(role if (finish, role) in rates["finish"] else "", {"rate": fr, "m": 0.0, "kg": 0.0, "missing": []})
			g["m"] += gross_m
			if weight > 0:
				g["kg"] += gross_m * weight
			else:
				g["missing"].append(desc)

	after_profiles = max([first[("Profile", n)] for n in metres] or [0]) + 0.5  # derived rows follow the profiles they coat
	for n, key in enumerate(sorted(groups)):
		g = groups[key]
		if g["m"] <= 0:
			continue
		per_kg = g["rate"]["basis"] == "Per Kg"
		qty = g["kg"] if per_kg else g["m"]
		label = f"Finish {finish}" + (f" ({key})" if key else "")
		line = _line("Finish", f"{finish}|{key}" if key else finish, colour_finish=finish, finish_type=finish_type, description=label,
					 unit_basis="kg" if per_kg else "m", net_quantity=qty, quantity=qty, rate=g["rate"]["rate"], gross_length_m=g["m"],
					 finish_rate=g["rate"]["rate"], finish_basis=g["rate"]["basis"], seq=after_profiles + n * 0.01,
					 finish_rate_source=f"{rates.get('sheet') or 'the cost sheet'}: " + (key or "all profile types"))
		if per_kg and g["missing"]:
			line.update(priced=0, note="No weight per metre for " + ", ".join(sorted(set(g["missing"]))) + ", so the per kg finish rate is incomplete")
		line["amount"] = line["quantity"] * line["rate"] if line["priced"] else 0.0
		lines.append(line)
	if unrated and finish_type != "Mill Finish":
		note = f"No finish rate on the cost sheet for {finish}" if not has_finish_rates else f"No finish rate on the cost sheet for {finish} on " + ", ".join(sorted(set(unrated)))
		lines.append(_line("Finish", finish, colour_finish=finish, finish_type=finish_type, description=f"Finish {finish}", priced=0, unit_basis="m", note=note,
						   finish_rate_source=note, seq=after_profiles))

	if glass_area > 0:
		spec = cfg.get("glass_specification")
		wastage = rates["glass_wastage"]
		gross = glass_area * (1 + wastage / 100.0)
		if not spec:
			lines.append(_line("Glass", "none", description="Glass (no glass specification chosen)", unit_basis="m2", net_quantity=glass_area,
							   wastage_percent=wastage, quantity=gross, priced=0, note="The configuration has no glass specification", seq=first[("Glass", "glass")]))
		else:
			rate = rates["rates"].get(("Glass", spec))
			line = _line("Glass", spec, glass_specification=spec, description=_describe((catalog.get("glass") or {}).get(spec), "spec_name", spec),
						 unit_basis="m2", net_quantity=glass_area, wastage_percent=wastage, quantity=gross, seq=first[("Glass", "glass")])
			if rate is None:
				line.update(priced=0, note=f"No rate on the cost sheet for glass {spec}")
			else:
				line.update(rate=rate["rate"], amount=gross * rate["rate"])
			lines.append(line)

	for kind, table, field, cat in (("Hardware", hardware, "hardware", "hardware"), ("Accessory", accessories, "item", "items")):
		for name, qty in sorted(table.items()):
			rec = (catalog.get(cat) or {}).get(name)
			desc = _describe(rec, "hardware_code" if kind == "Hardware" else "item_name", name)
			line = _line(kind, name, description=desc, unit_basis="nos", net_quantity=qty, quantity=qty, seq=first[(kind, name)], **{field: name})
			rate = rates["rates"].get((kind, name))
			if rate is None:
				line.update(priced=0, note=f"No rate on the cost sheet for {desc}")
			else:
				line.update(rate=rate["rate"], amount=qty * rate["rate"])
			lines.append(line)

	for text, pos in loose:
		lines.append(_line("Other", text, description=text, priced=0, note=f"Unresolved component: {text}", seq=pos))
	lines.sort(key=lambda l: (KIND_ORDER.index(l["material_kind"]), l["description"]))
	return lines, warnings


# ---------------------------------------------------------------- cost of one unit
def process_charges(area_sqm, process):
	"""Per-unit conversion charges of one opening from the picked process row: {kind: amount}."""
	p = process or {}

	def charge(per_sqm, per_opening):
		return _flt(p.get(per_sqm)) * area_sqm + _flt(p.get(per_opening))

	return {
		"Fabrication": charge("fabrication_per_sqm", "fabrication_per_opening"),
		"Labour": charge("labour_per_sqm", "labour_per_opening"),
		"Installation": charge("installation_per_sqm", "installation_per_opening"),
		"Transport": charge("transport_per_sqm", "transport_per_opening"),
	}


def price_opening(lines, area_sqm, process, overhead_percent, margin_percent, contingency_percent=0, has_process=None):
	"""Cost build-up for one unit. `process` is the picked conversion row (company currency) or None.

	direct	  = material + fabrication + labour + installation + transport
	contingency = direct x contingency %
	overhead	= (direct + contingency) x overhead %
	cost		= direct + contingency + overhead
	margin	  = cost x margin %   (markup on cost);   selling = cost + margin
	"""
	material = sum(l["amount"] for l in lines)
	ch = process_charges(area_sqm, process)
	fab, lab, inst, trans = ch["Fabrication"], ch["Labour"], ch["Installation"], ch["Transport"]
	direct = material + fab + lab + inst + trans
	contingency = direct * _flt(contingency_percent) / 100.0
	overhead = (direct + contingency) * _flt(overhead_percent) / 100.0
	cost = direct + contingency + overhead
	margin = cost * _flt(margin_percent) / 100.0
	unpriced = sum(1 for l in lines if not l["priced"]) + (0 if (process if has_process is None else has_process) else 1)
	return {
		"unit_material": money(material), "unit_fabrication": money(fab), "unit_labour": money(lab), "unit_installation": money(inst),
		"unit_transport": money(trans), "unit_contingency": money(contingency), "unit_overhead": money(overhead),
		"unit_cost": money(cost), "unit_margin": money(margin), "unit_selling": money(cost + margin),
		"unpriced_count": unpriced,
	}


def item_cost_lines(lines, area_sqm, process):
	"""The detailed cost sheet of ONE unit of an opening: every priced material line, then the conversion charges.
	Their amounts add up to the opening's direct cost, so the breakdown and the item can never disagree."""
	out = [
		{"line_kind": l["material_kind"], "description": l["description"], "unit_basis": l["unit_basis"], "quantity": round(l["quantity"], 3),
		 "rate": round(l["rate"], 4), "unit_amount": money(l["amount"]), "priced": l["priced"], "note": l["note"]}
		for l in lines
	]
	p = process or {}
	basis = {
		"Fabrication": ("fabrication_per_sqm", "fabrication_per_opening"), "Labour": ("labour_per_sqm", "labour_per_opening"),
		"Installation": ("installation_per_sqm", "installation_per_opening"), "Transport": ("transport_per_sqm", "transport_per_opening"),
	}
	for kind, amount in process_charges(area_sqm, process).items():
		if not process:
			continue
		per_sqm, per_opening = (_flt(p.get(k)) for k in basis[kind])
		if not amount and not per_sqm and not per_opening:
			continue
		text = f"{per_sqm:g}/m2 x {area_sqm:.3f} m2 + {per_opening:g}/opening"
		out.append({"line_kind": kind, "description": f"{kind} ({text})", "unit_basis": "unit", "quantity": 1.0, "rate": money(amount),
					"unit_amount": money(amount), "priced": 1, "note": ""})
	return out


# ---------------------------------------------------------------- bill of materials over all openings
def _merge_lines(per_opening):
	merged = {}
	for qty, lines in per_opening:
		for l in lines:
			m = merged.get(l["key"])
			if m is None:
				m = merged[l["key"]] = {**l, "net_quantity": 0.0, "quantity": 0.0, "gross_length_m": 0.0, "priced": 1}
			m["net_quantity"] += l["net_quantity"] * qty
			m["quantity"] += l["quantity"] * qty
			m["gross_length_m"] += l["gross_length_m"] * qty
			if not l["priced"]:
				m["priced"] = 0
				m["note"] = m["note"] or l["note"]
	out = []
	for m in merged.values():
		m["amount"] = m["quantity"] * m["rate"] if m["priced"] else 0.0
		out.append({
			**{k: v for k, v in m.items() if k not in ("key", "seq")},
			"net_quantity": round(m["net_quantity"], 3), "quantity": round(m["quantity"], 3), "gross_length_m": round(m["gross_length_m"], 3),
			"rate": round(m["rate"], 4), "finish_rate": None if m["finish_rate"] is None else round(m["finish_rate"], 4), "amount": money(m["amount"]), "wastage_percent": round(m["wastage_percent"], 2),
			"_seq": m["seq"],
		})
	return out


def aggregate_bom(per_opening):
	"""`per_opening` is [(quantity, lines)]. Same material -> one line with quantities multiplied by the opening quantity."""
	out = _merge_lines(per_opening)
	out.sort(key=lambda l: (KIND_ORDER.index(l["material_kind"]), l["description"]))
	for l in out:
		l.pop("_seq")
	return out


def bom_by_opening(per_opening):
	"""`per_opening` is [(quantity, lines, {opening_ref, configuration_title})]. One group of rows per opening, each group in the order
	of that configuration's Components table, and every row names its opening and configuration. Quantities are multiplied by the
	opening quantity, so the amounts add up to the same total as a merged bill."""
	out = []
	for qty, lines, ident in per_opening:
		rows = _merge_lines([(qty, lines)])
		rows.sort(key=lambda l: l["_seq"])
		for l in rows:
			l.pop("_seq")
			out.append({**l, "opening_ref": ident.get("opening_ref"), "opening_series": ident.get("opening_series"), "configuration_title": ident.get("configuration_title")})
	return out


# ---------------------------------------------------------------- the estimate
def _section(o):
	"""The section an opening is grouped under: its building, or General."""
	return (o.get("building") or "").strip() or "General"


def _location(o):
	return " / ".join(x for x in (o.get("building"), o.get("floor"), o.get("room")) if x)


def build_estimate(inp):
	"""Cost every active opening of an enquiry.

	inp: openings [{name, opening_ref, building, floor, room, quantity, configuration}], configs {name: {technology,
	colour_finish, glass_specification, width_mm, height_mm, profile_wastage, components}}, catalog, sheet,
	conversion_rate, overhead_percent, margin_percent, contingency_percent, tax_percent.
	Returns items (one per opening), item_costs (the per-opening detailed cost sheet), sections, materials (the aggregate BOM) and totals.
	"""
	out = {"errors": [], "warnings": [], "items": [], "item_costs": [], "sections": [], "materials": [], "totals": {}, "unpriced_count": 0}
	conversion = _flt(inp.get("conversion_rate"))
	if conversion <= 0:
		out["errors"].append("The conversion rate must be greater than zero")
	openings = inp.get("openings") or []
	if not openings:
		out["errors"].append("The enquiry has no active openings to estimate")
	if out["errors"]:
		return out
	amount = _flt(inp.get("contingency_amount"))
	if amount < 0:
		out["errors"].append("The contingency amount cannot be negative")
		return out
	if amount > 0:
		# A lump sum is spread over the openings in proportion to their direct cost, which is the same as one percentage of the direct cost.
		base = build_estimate({**inp, "contingency_amount": 0, "contingency_percent": 0})
		if base["errors"]:
			return base
		direct = sum(base["totals"][k] for k in ("total_material", "total_fabrication", "total_labour", "total_installation", "total_transport"))
		if direct <= 0:
			out["errors"].append("A contingency amount needs a direct cost to spread it over; price the openings first")
			return out
		inp = {**inp, "contingency_percent": amount / direct * 100.0, "contingency_amount": 0}
		out["contingency_amount"] = amount
	project_errors = project_rate_errors(inp.get("rate_overrides"), inp.get("opening_rates"), *(_flt((inp.get(k) or {}).get(f)) for k, f in (
		("labour", "rate"), ("transport", "rate"), ("labour", "quantity"), ("transport", "quantity"))))
	if project_errors:
		out["errors"].extend(project_errors)
		return out
	rates = index_rates(apply_rate_overrides(inp["sheet"], inp.get("rate_overrides")), conversion)
	units = []
	for o in openings:
		c = (inp.get("configs") or {}).get(o.get("configuration")) if o.get("configuration") else None
		if c:
			units.append({"key": o.get("name"), "series": (o.get("opening_series") or "").strip(), "quantity": int(_flt(o.get("quantity"))),
						  "area_sqm": _flt(c.get("width_mm")) * _flt(c.get("height_mm")) / 1e6})
	plan, lump = lump_plan(units, inp.get("labour") or {}, inp.get("transport") or {}, inp.get("opening_rates"), conversion)
	out["lump"] = lump
	for series in lump["unmatched"]:
		out["warnings"].append(f"Opening rates: no costed opening has the series {series}")
	overhead, margin = _flt(inp.get("overhead_percent")), _flt(inp.get("margin_percent"))
	contingency = _flt(inp.get("contingency_percent"))
	per_opening, no_config, missing_process = [], 0, set()
	for o in openings:
		qty = int(_flt(o.get("quantity")))
		row = {
			"project_opening": o.get("name"), "opening_ref": o.get("opening_ref"), "opening_series": o.get("opening_series"), "location": _location(o), "section": _section(o), "quantity": qty,
			"configuration": None, "technology": None, "width_mm": 0.0, "height_mm": 0.0, "area_sqm": 0.0,
		}
		cfg = (inp.get("configs") or {}).get(o.get("configuration")) if o.get("configuration") else None
		if cfg is None:
			no_config += 1
			row.update(unpriced_count=1, remarks="No approved configuration", unit_material=0, unit_fabrication=0, unit_labour=0, unit_installation=0,
					   unit_transport=0, unit_contingency=0, unit_overhead=0, unit_cost=0, unit_margin=0, unit_selling=0, total_cost=0, total_selling=0)
			out["warnings"].append(f"Opening {o.get('opening_ref') or o.get('name')}: no approved configuration")
			out["items"].append(row)
			continue
		if qty <= 0:
			out["warnings"].append(f"Opening {o.get('opening_ref') or o.get('name')}: quantity is 0, so it adds nothing")
		lines, _ = opening_materials(cfg.get("components"), cfg, inp.get("catalog") or {}, rates, _flt(cfg.get("profile_wastage")))
		area = _flt(cfg.get("width_mm")) * _flt(cfg.get("height_mm")) / 1e6
		tech = cfg.get("technology")
		process = pick_process(rates["process"], tech)
		if not process:
			missing_process.add(tech or "unknown")
		found = bool(process)
		project = plan.get(o.get("name")) or {}
		if project:  # labour or transport entered on the estimate replaces the cost sheet's for this opening
			process = dict(process or {})
			if "labour" in project:
				process.update(labour_per_sqm=0.0, labour_per_opening=project["labour"])
			if "transport" in project:
				process.update(transport_per_sqm=0.0, transport_per_opening=project["transport"])
		priced = price_opening(lines, area, process, overhead, margin, contingency, has_process=found)
		remarks = "; ".join(dict.fromkeys(l["note"] for l in lines if not l["priced"] and l["note"]))
		if not found:
			remarks = "; ".join(x for x in (remarks, f"No fabrication or installation rate for {tech}") if x)
		row.update(
			configuration=o.get("configuration"), technology=tech, width_mm=_flt(cfg.get("width_mm")), height_mm=_flt(cfg.get("height_mm")),
			area_sqm=round(area, 3), remarks=remarks, total_cost=money(priced["unit_cost"] * qty), total_selling=money(priced["unit_selling"] * qty),
			**priced,
		)
		out["items"].append(row)
		for cl in item_cost_lines(lines, area, process if (found or project) else None):
			out["item_costs"].append({
				"project_opening": o.get("name"), "opening_ref": o.get("opening_ref"), "section": row["section"], "opening_quantity": qty,
				**cl, "total_amount": money(cl["unit_amount"] * qty),
			})
		per_opening.append((qty, lines, {"opening_ref": o.get("opening_ref"), "opening_series": o.get("opening_series"), "configuration_title": cfg.get("title") or o.get("opening_ref")}))
	out["materials"] = bom_by_opening(per_opening)
	for tech in sorted(missing_process):
		out["warnings"].append(f"The cost sheet has no fabrication or installation rate for {tech} (and no row for All)")
	for m in out["materials"]:
		if not m["priced"]:
			out["warnings"].append(m["note"])
	out["warnings"] = list(dict.fromkeys(out["warnings"]))
	unpriced = {l["key"] for _qty, lines, _ident in per_opening for l in lines if not l["priced"]}  # one per material, not per opening
	out["unpriced_count"] = len(unpriced) + no_config + len(missing_process)
	out["totals"] = estimate_totals(out["items"], out["unpriced_count"], inp.get("tax_percent"))
	out["sections"] = section_totals(out["items"])
	problems = verify_estimate(out)
	if problems:
		out["errors"].extend("Internal consistency check failed: " + p for p in problems)
	return out


def estimate_totals(items, unpriced_count=0, tax_percent=0):
	def total(unit_key):
		return money(sum(i.get(unit_key, 0) * i["quantity"] for i in items))

	material, fab, labour, inst, transport, contingency, overhead, margin = (
		total(k) for k in ("unit_material", "unit_fabrication", "unit_labour", "unit_installation", "unit_transport", "unit_contingency", "unit_overhead", "unit_margin")
	)
	cost = money(sum(i["total_cost"] for i in items))
	selling = money(sum(i["total_selling"] for i in items))
	tax = money(selling * _flt(tax_percent) / 100.0)
	return {
		"total_openings": len(items), "total_units": sum(i["quantity"] for i in items), "unpriced_count": unpriced_count,
		"total_material": material, "total_fabrication": fab, "total_labour": labour, "total_installation": inst, "total_transport": transport,
		"total_contingency": contingency, "total_overhead": overhead,
		"total_cost": cost, "total_margin": money(selling - cost), "total_selling": selling,
		"margin_of_selling_percent": round((selling - cost) / selling * 100, 2) if selling > 0 else 0.0,
		"tax_percent": _flt(tax_percent), "total_tax": tax, "grand_total": money(selling + tax),
	}


SECTION_SUMS = (
	"unit_material", "unit_fabrication", "unit_labour", "unit_installation", "unit_transport", "unit_contingency", "unit_overhead", "unit_margin",
)


def section_totals(items):
	"""One row per section (building): the same sums the estimate takes, so sections always add up to it."""
	sections = {}
	for i in items:
		s = sections.setdefault(i.get("section") or "General", {
			"section": i.get("section") or "General", "openings": 0, "units": 0, "area_sqm": 0.0,
			**{k.replace("unit_", "total_"): 0.0 for k in SECTION_SUMS}, "total_cost": 0.0, "total_selling": 0.0,
		})
		q = i["quantity"]
		s["openings"] += 1
		s["units"] += q
		s["area_sqm"] += i.get("area_sqm", 0) * q
		for k in SECTION_SUMS:
			s[k.replace("unit_", "total_")] += i.get(k, 0) * q
		s["total_cost"] += i["total_cost"]
		s["total_selling"] += i["total_selling"]
	out = []
	for s in sections.values():
		s["total_margin"] = s["total_selling"] - s["total_cost"]  # the estimate defines margin the same way: selling less cost
		out.append({k: (money(v) if k.startswith("total_") else round(v, 3) if k == "area_sqm" else v) for k, v in s.items()})
	return out


def verify_estimate(out, tolerance=0.01):
	"""The single-source-of-truth checks: each level must equal the sum of the level below it. Returns a list of problems."""
	problems = []
	by_open, n_open = {}, {}
	for c in out.get("item_costs") or []:
		by_open[c["project_opening"]] = by_open.get(c["project_opening"], 0.0) + c["unit_amount"]
		n_open[c["project_opening"]] = n_open.get(c["project_opening"], 0) + 1
	for i in out.get("items") or []:
		if i.get("configuration") is None:
			continue
		direct = i["unit_material"] + i["unit_fabrication"] + i["unit_labour"] + i["unit_installation"] + i["unit_transport"]
		listed = by_open.get(i["project_opening"], 0.0)
		if abs(direct - listed) > tolerance + 0.0005 * n_open.get(i["project_opening"], 0):
			problems.append(f"opening {i.get('opening_ref') or i['project_opening']}: the cost sheet lines add up to {listed:.3f}, the opening shows {direct:.3f}")
		expected = direct + i["unit_contingency"] + i["unit_overhead"]
		if abs(expected - i["unit_cost"]) > tolerance:
			problems.append(f"opening {i.get('opening_ref') or i['project_opening']}: cost {i['unit_cost']:.3f} is not its components ({expected:.3f})")
	t = out.get("totals") or {}
	secs = out.get("sections") or []
	# Unit figures are held to 3 decimals and multiplied by the quantity, so the rounding slack grows with the number of units.
	slack = tolerance * max(1, len(secs)) + 0.001 * (t.get("total_units") or 0)
	for key in ("total_material", "total_fabrication", "total_labour", "total_installation", "total_transport", "total_contingency", "total_overhead",
				"total_margin", "total_cost", "total_selling"):
		if secs and abs(sum(s[key] for s in secs) - t[key]) > slack:
			problems.append(f"sections do not add up to {key}")
	if t and abs(t["grand_total"] - (t["total_selling"] + t["total_tax"])) > tolerance:
		problems.append("grand total is not selling plus tax")
	return problems


BREAKDOWN = (
	("Materials", "total_material"), ("Fabrication", "total_fabrication"), ("Labour", "total_labour"), ("Installation", "total_installation"),
	("Transport", "total_transport"), ("Contingency", "total_contingency"), ("Overhead", "total_overhead"), ("Margin", "total_margin"),
)


def cost_breakdown(totals):
	"""The estimate's selling price split by cost category, with each share in %. The parts add up to the total selling."""
	selling = _flt(totals.get("total_selling"))
	rows = [{"category": label, "amount": money(totals.get(key)), "percent": round(_flt(totals.get(key)) / selling * 100, 2) if selling > 0 else 0.0}
			for label, key in BREAKDOWN]
	return rows


COMPARE_KEYS = ("quantity", "unit_cost", "unit_selling", "total_cost", "total_selling")


def compare_estimates(old_items, new_items):
	"""Opening-by-opening comparison of two estimate versions (rows are dicts with opening_ref, project_opening and COMPARE_KEYS).
	Openings are matched on the project opening, else on the ref. Returns rows with status Added / Removed / Changed / Same and the differences."""
	def key(i):
		return i.get("project_opening") or i.get("opening_ref")

	old = {key(i): i for i in old_items or []}
	new = {key(i): i for i in new_items or []}
	rows = []
	for k in list(new) + [k for k in old if k not in new]:
		o, n = old.get(k), new.get(k)
		row = {"opening_ref": (n or o).get("opening_ref"), "project_opening": (n or o).get("project_opening")}
		for f in COMPARE_KEYS:
			row[f"old_{f}"] = _flt(o.get(f)) if o else None
			row[f"new_{f}"] = _flt(n.get(f)) if n else None
			row[f"diff_{f}"] = money(_flt(n.get(f) if n else 0) - _flt(o.get(f) if o else 0))
		row["status"] = "Added" if o is None else "Removed" if n is None else "Changed" if any(abs(row[f"diff_{f}"]) > 0.0005 for f in COMPARE_KEYS) else "Same"
		rows.append(row)
	return rows


def profile_wastage_for(system_percent, technology, settings):
	"""System override when set (0 means not set), else the technology default from the Aluworks Settings."""
	if _flt(system_percent) > 0:
		return _flt(system_percent)
	key = {"Aluminium": "default_wastage_aluminium", "uPVC": "default_wastage_upvc", "Wood": "default_wastage_wood"}.get(technology)
	return _flt((settings or {}).get(key)) if key else 0.0
