"""Material requirement and stock planning rules (framework-free).

A requirement is built once per Sales Order from the approved estimate, opening by opening:
  line quantity = the estimate's material line for one unit x the opening quantity, expressed in the stock unit of the item
Profiles are estimated in metres (cut length + wastage). The item may be stocked in metres, in kilograms (needs the weight
per metre) or in bars (the standard bar length of the profile). Glass is estimated in m2 and its item must be stocked in m2.
Hardware and accessories are counted in units. Finishes are a process, not a stock item, and are left out.

Reservation is soft and per opening: a line is reserved from free stock (on hand less every active reservation), in order,
and never takes stock another order already holds. Purchasing asks for the shortage, rounded up to whole units where the
stock unit is a whole unit (bars, pieces).
"""

import math

EPS = 1e-6
METRE_UOMS = {"m", "mtr", "meter", "metre", "meters", "metres"}
SQM_UOMS = {"m2", "sqm", "sq m", "sq. m", "sq.m", "square meter", "square metre", "square meters", "square metres", "sq meter", "sq. meter", "sq metre"}
KG_UOMS = {"kg", "kgs", "kilogram", "kilograms"}
SERVICE_KINDS = ("Finish", "Other")


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def uom_kind(uom):
	u = " ".join(str(uom or "").lower().replace("²", "2").split())
	if u in METRE_UOMS:
		return "m"
	if u in SQM_UOMS:
		return "m2"
	if u in KG_UOMS:
		return "kg"
	return "unit"


def is_whole_uom(uom):
	"""Bars, pieces and the like are bought whole; metres, m2 and kg are not."""
	return uom_kind(uom) == "unit"


def stock_quantity(kind, basis_quantity, gross_length_m, uom, bar_length_mm=0, weight_per_metre_kg=0):
	"""Return (quantity in the item's stock unit, problem). `problem` is "" when the conversion is possible."""
	uk = uom_kind(uom)
	if kind == "Profile":
		metres = _f(gross_length_m)
		if uk == "m":
			return round(metres, 3), ""
		if uk == "kg":
			if _f(weight_per_metre_kg) <= 0:
				return 0.0, "The profile has no weight per metre, so a kilogram item cannot be planned"
			return round(metres * _f(weight_per_metre_kg), 3), ""
		if uk == "m2":
			return 0.0, f"A profile cannot be stocked in {uom}"
		if _f(bar_length_mm) <= 0:
			return 0.0, "The profile has no standard bar length"
		return round(metres * 1000.0 / _f(bar_length_mm), 4), ""
	if kind == "Glass":
		if uk != "m2":
			return 0.0, f"The glass item must be stocked in square metres (it is stocked in {uom})"
		return round(_f(basis_quantity), 3), ""
	return round(_f(basis_quantity), 3), ""


def basis_of(line):
	"""(quantity in the estimate's unit, unit label) for one material line of one unit of an opening."""
	kind = line.get("material_kind")
	if kind == "Profile":
		return _f(line.get("gross_length_m")), "m"
	if kind == "Glass":
		return _f(line.get("quantity")), "m2"
	return _f(line.get("quantity")), "nos"


def build_lines(openings, info):
	"""Requirement lines, one per opening and material.

	openings: [{project_opening, opening_ref, location, quantity, lines}] with `lines` from the estimate engine for ONE unit.
	info: {"ref_item": {(kind, ref): item}, "items": {item: {uom, item_name, disabled}}, "profiles": {name: {bar_mm, weight}}}.
	"""
	out = []
	for o in openings:
		qty = int(_f(o.get("quantity")))
		for line in o.get("lines") or []:
			kind = line.get("material_kind")
			ref = line.get("profile") or line.get("hardware") or line.get("glass_specification") or line.get("item") or line.get("colour_finish")
			row = {
				"project_opening": o.get("project_opening"), "opening_ref": o.get("opening_ref"), "location": o.get("location"),
				"material_kind": kind, "description": line.get("description"), "profile": line.get("profile"), "hardware": line.get("hardware"),
				"glass_specification": line.get("glass_specification"), "item": None, "uom": None, "basis_unit": "", "basis_quantity": 0.0,
				"quantity": 0.0, "status": "Stock", "note": "",
			}
			basis, unit = basis_of(line)
			row["basis_unit"] = unit
			row["basis_quantity"] = round(basis * qty, 3)
			if kind in SERVICE_KINDS:
				row.update(status="Service", note="A process, not a stock item")
				out.append(row)
				continue
			if qty <= 0:
				row.update(status="Skipped", note="Quantity is 0")
				out.append(row)
				continue
			item = line.get("item") if kind == "Accessory" else (info.get("ref_item") or {}).get((kind, ref))
			rec = (info.get("items") or {}).get(item) if item else None
			if not item:
				row.update(status="No Item", note=f"No thinkNXG ERP Item is linked to this {kind.lower()}")
			elif not rec:
				row.update(item=item, status="Problem", note=f"Item {item} was not found")
			elif rec.get("disabled"):
				row.update(item=item, uom=rec.get("uom"), status="Problem", note=f"Item {item} is disabled")
			else:
				prof = (info.get("profiles") or {}).get(line.get("profile")) or {}
				q, problem = stock_quantity(kind, basis * qty, basis * qty, rec.get("uom"), prof.get("bar_mm"), prof.get("weight"))
				row.update(item=item, uom=rec.get("uom"))
				if problem:
					row.update(status="Problem", note=problem)
				else:
					row["quantity"] = q
			out.append(row)
	return out


def summarize(lines):
	"""One row per item: required quantity, rounded up to whole units where the stock unit is whole."""
	totals, uoms, order = {}, {}, []
	for l in lines:
		if l.get("status") != "Stock" or not l.get("item"):
			continue
		if l["item"] not in totals:
			order.append(l["item"])
			totals[l["item"]], uoms[l["item"]] = 0.0, l.get("uom")
		totals[l["item"]] += _f(l.get("quantity"))
	return [{"item": i, "uom": uoms[i], "required_qty": purchase_round(totals[i], uoms[i]), "raw_qty": round(totals[i], 6)} for i in sorted(order)]


def purchase_round(qty, uom):
	qty = round(_f(qty), 6)
	return float(math.ceil(qty - EPS)) if is_whole_uom(uom) else round(qty, 3)


def allocate(lines, free):
	"""Top up the reservation of each line from free stock, in order. Never takes back, never exceeds the need.

	lines: [{id, item, quantity, reserved}] in priority order. free: {item: free quantity}. Returns {id: new reserved}."""
	left = {k: max(_f(v), 0.0) for k, v in (free or {}).items()}
	out = {}
	for l in lines:
		have = _f(l.get("reserved"))
		need = max(_f(l.get("quantity")) - have, 0.0)
		take = min(need, left.get(l["item"], 0.0)) if need > EPS else 0.0
		if take > EPS:
			left[l["item"]] -= take
		out[l["id"]] = round(have + (take if take > EPS else 0.0), 6)
	return out


def item_position(required, reserved, requested, uom):
	"""Shortage after reservation, and what is still to be requested after earlier requests."""
	shortage = max(_f(required) - _f(reserved), 0.0)
	shortage = purchase_round(shortage, uom) if shortage > EPS else 0.0
	to_request = max(shortage - _f(requested), 0.0)
	return {"shortage_qty": round(shortage, 3), "to_request_qty": round(to_request, 3)}


def estimate_differences(computed, stored, tolerance=0.0015):
	"""Compare the bill of materials rebuilt from the configurations with the one stored on the approved estimate."""
	def key(m):
		return (m.get("material_kind"), m.get("description"))

	mine, theirs = {}, {}
	for m in computed:
		mine[key(m)] = mine.get(key(m), 0) + _f(m.get("quantity"))
	for m in stored:  # an estimate lists each opening's materials apart, so the same material can appear on several rows
		theirs[key(m)] = theirs.get(key(m), 0) + _f(m.get("quantity"))
	out = []
	for k in sorted(set(mine) | set(theirs), key=str):
		a, b = mine.get(k), theirs.get(k)
		if a is None:
			out.append(f"{k[0]} {k[1]}: on the estimate but no longer produced")
		elif b is None:
			out.append(f"{k[0]} {k[1]}: produced now but not on the estimate")
		elif abs(a - b) > tolerance:
			out.append(f"{k[0]} {k[1]}: estimate {b}, now {a}")
	return out


def required_by(delivery_date, lead_days, today):
	"""Order materials `lead_days` before delivery, and never in the past. Dates are datetime.date."""
	from datetime import timedelta

	if not delivery_date:
		return today
	due = delivery_date - timedelta(days=int(_f(lead_days)))
	return due if due > today else today
