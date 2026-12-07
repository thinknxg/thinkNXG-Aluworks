"""Cutting rules (framework-free): profile bars and glass sheets.

Profile bars
  Pieces are grouped per profile and colour. Within a group they are placed first-fit-decreasing: longest piece first, into the
  first bar that still has room. Registered offcuts are tried first (shortest first, so the smallest remnant that fits is used up),
  then new bars are opened. A new bar loses `trim` at each end. Every piece is followed by one saw cut of `kerf`; the last piece of a
  bar that is used up exactly needs no cut after it. What is left over is a reusable offcut when it is at least `min_offcut` long,
  otherwise scrap.

  stock length = trim + pieces + kerf + remainder   (for a new bar; an offcut has no trim)

Glass sheets
  Pieces of one glass specification are nested on stock sheets in horizontal strips ("shelves"): each strip is cut across the full
  sheet width first, then the pieces are cut from the strip, so every cut runs edge to edge (guillotine). Pieces are placed tallest
  first; with rotation allowed each piece takes the orientation that gives the lower strip. `trim` is lost on all four edges and
  `gap` is left between pieces and between strips.
"""

import html
import math

EPS = 1e-6
MAX_PIECES = 20000


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def fmt_mm(v):
	v = round(_f(v), 1)
	return str(int(v)) if abs(v - int(v)) < 1e-9 else f"{v:.1f}"


# ---------------------------------------------------------------- pieces from configurations
def pieces_from_openings(openings):
	"""Individual profile pieces and glass panes of every opening, one dict per physical piece.

	openings: [{opening_ref, quantity, colour_finish, glass_specification,
				components: [{component_kind, profile, element, description, qty, length_mm, width_mm, height_mm, cut_angle}]}]
	Returns (bar_pieces, glass_pieces, warnings). Raises ValueError when there are absurdly many pieces.
	"""
	bars, glass, warnings = [], [], []
	for o in openings:
		ref = o.get("opening_ref") or ""
		units = int(round(_f(o.get("quantity"))))
		if units <= 0:
			warnings.append(f"Opening {ref} has quantity 0, so nothing is cut for it")
			continue
		for c in o.get("components") or []:
			kind = c.get("component_kind")
			if kind not in ("Profile", "Glass"):
				continue
			per = _f(c.get("qty"))
			count = int(round(per))
			if abs(per - count) > EPS:
				count = int(math.ceil(per - EPS))
				warnings.append(f"Opening {ref} {c.get('element') or ''}: quantity {per:g} is not whole, {count} cut")
			count *= units
			if count <= 0:
				continue
			name = c.get("element") or c.get("description") or kind
			if kind == "Profile":
				length = _f(c.get("length_mm"))
				if not c.get("profile"):
					warnings.append(f"Opening {ref} {name}: no profile is set, so it cannot be cut")
				elif length <= 0:
					warnings.append(f"Opening {ref} {name}: no cut length")
				else:
					for _i in range(count):
						bars.append({
							"profile": c["profile"], "colour": o.get("colour_finish") or "", "length": length, "opening_ref": ref,
							"element": name, "cut_angle": c.get("cut_angle") or "", "description": c.get("description") or "",
						})
			else:
				w, h = _f(c.get("width_mm")), _f(c.get("height_mm"))
				spec = o.get("glass_specification")
				if not spec:
					warnings.append(f"Opening {ref} {name}: no glass specification is set, so the glass cannot be cut")
				elif w <= 0 or h <= 0:
					warnings.append(f"Opening {ref} {name}: no glass size")
				else:
					for _i in range(count):
						glass.append({"spec": spec, "w": w, "h": h, "opening_ref": ref, "element": name})
		if len(bars) + len(glass) > MAX_PIECES:
			raise ValueError(f"More than {MAX_PIECES} pieces. Split the order before planning the cutting.")
	for i, p in enumerate(bars, 1):
		p["id"] = i
	for i, p in enumerate(glass, 1):
		p["id"] = i
	return bars, glass, warnings


# ---------------------------------------------------------------- bars
def _bin(source, stock, usable, offcut_id=None, trim=0.0):
	return {"source": source, "stock_mm": stock, "usable": usable, "offcut": offcut_id, "trim": trim, "pieces": [], "sum": 0.0}


def _finish(b, kerf, min_offcut):
	n = len(b["pieces"])
	room = b["usable"] - b["sum"] - n * kerf
	if room >= -EPS:
		kerf_mm, rem = n * kerf, max(room, 0.0)
	else:
		kerf_mm = (n - 1) * kerf
		rem = max(b["usable"] - b["sum"] - kerf_mm, 0.0)
	if min_offcut > 0 and rem >= min_offcut - EPS:
		kind = "Reusable Offcut"
	elif rem > 0.05:
		kind = "Scrap"
	else:
		kind, rem = "None", 0.0
	pos, start = [], b["trim"]
	for p in b["pieces"]:
		pos.append(round(start, 3))
		start += p["length"] + kerf
	loss = b["stock_mm"] - b["sum"] - rem
	waste = loss + (rem if kind != "Reusable Offcut" else 0.0)
	return {
		"source": b["source"], "offcut": b["offcut"], "stock_mm": b["stock_mm"], "pieces": b["pieces"], "positions": pos,
		"used_mm": b["sum"], "loss_mm": round(loss, 3), "remainder_mm": round(rem, 3), "remainder_kind": kind, "waste_mm": round(waste, 3),
		"utilisation_percent": round(100.0 * b["sum"] / b["stock_mm"], 2) if b["stock_mm"] else 0.0,
	}


def optimise_bars(pieces, bar_mm, kerf=0.0, trim=0.0, offcuts=(), min_offcut=300.0):
	"""First-fit-decreasing for one profile and colour. offcuts: [{id, length}]. Returns {bars, unplaced}."""
	bar_mm, kerf, trim = _f(bar_mm), _f(kerf), _f(trim)
	usable_new = bar_mm - 2 * trim
	bins = [_bin("Offcut", _f(o["length"]), _f(o["length"]), o["id"]) for o in sorted(offcuts, key=lambda o: (_f(o["length"]), str(o["id"])))]
	unplaced = []
	for p in sorted(pieces, key=lambda p: (-_f(p["length"]), str(p.get("id")))):
		length = _f(p["length"])
		target = None
		for b in bins:
			if b["sum"] + length + len(b["pieces"]) * kerf <= b["usable"] + EPS:
				target = b
				break
		if target is None:
			if length > usable_new + EPS:
				unplaced.append(p)
				continue
			target = _bin("New Bar", bar_mm, usable_new, None, trim)
			bins.append(target)
		target["pieces"].append(p)
		target["sum"] += length
	return {"bars": [_finish(b, kerf, _f(min_offcut)) for b in bins if b["pieces"]], "unplaced": unplaced}


def describe_cuts(pieces):
	"""'2 x 1200, 1 x 950' for pieces already in sawing order."""
	out, last, n = [], None, 0
	for p in pieces:
		v = round(_f(p["length"]), 1)
		if v == last:
			n += 1
			continue
		if last is not None:
			out.append(f"{n} x {fmt_mm(last)}")
		last, n = v, 1
	if last is not None:
		out.append(f"{n} x {fmt_mm(last)}")
	return ", ".join(out)


def plan_bars(pieces, profiles, kerf=0.0, trim=0.0, min_offcut=300.0, offcuts=(), default_bar_mm=6000.0):
	"""Plan every profile and colour of an order.

	profiles: {name: {bar_mm, item}}; offcuts: [{id, profile, colour, length}] (available ones).
	Returns {bars, summary, unplaced, warnings}; each bar carries bar_no, profile and colour.
	"""
	groups = {}
	for p in pieces:
		groups.setdefault((p["profile"], p.get("colour") or ""), []).append(p)
	bars, summary, unplaced, warnings = [], [], [], []
	number = 0
	for profile, colour in sorted(groups):
		bar_mm = _f((profiles.get(profile) or {}).get("bar_mm"))
		if bar_mm <= 0:
			bar_mm = default_bar_mm
			warnings.append(f"{profile} has no standard bar length; {fmt_mm(bar_mm)} mm was assumed")
		mine = [o for o in offcuts if o["profile"] == profile and (o.get("colour") or "") == colour]
		res = optimise_bars(groups[(profile, colour)], bar_mm, kerf, trim, mine, min_offcut)
		for p in res["unplaced"]:
			unplaced.append(p)
			warnings.append(
				f"Opening {p['opening_ref']} {p['element']} ({profile}) is {fmt_mm(p['length'])} mm, longer than the {fmt_mm(bar_mm - 2 * _f(trim))} mm "
				f"usable on a {fmt_mm(bar_mm)} mm bar"
			)
		stock = waste = reusable = cut = 0.0
		new_bars = offcut_bars = count = 0
		for b in res["bars"]:
			number += 1
			b.update(bar_no=number, profile=profile, colour=colour)
			bars.append(b)
			stock += b["stock_mm"]
			waste += b["waste_mm"]
			cut += b["used_mm"]
			count += len(b["pieces"])
			if b["remainder_kind"] == "Reusable Offcut":
				reusable += b["remainder_mm"]
			if b["source"] == "New Bar":
				new_bars += 1
			else:
				offcut_bars += 1
		summary.append({
			"profile": profile, "colour": colour, "item": (profiles.get(profile) or {}).get("item"), "bar_mm": bar_mm, "pieces": count,
			"new_bars": new_bars, "offcut_bars": offcut_bars, "piece_length_m": round(cut / 1000.0, 3), "stock_mm": stock, "waste_mm": waste,
			"waste_percent": round(100.0 * waste / stock, 2) if stock else 0.0, "reusable_m": round(reusable / 1000.0, 3),
		})
	return {"bars": bars, "summary": summary, "unplaced": unplaced, "warnings": warnings}


def bar_totals(summary):
	stock = sum(s["stock_mm"] for s in summary)
	waste = sum(s["waste_mm"] for s in summary)
	return {
		"new_bars": sum(s["new_bars"] for s in summary), "offcut_bars": sum(s["offcut_bars"] for s in summary),
		"pieces": sum(s["pieces"] for s in summary), "waste_percent": round(100.0 * waste / stock, 2) if stock else 0.0,
	}


# ---------------------------------------------------------------- glass
def nest_glass(pieces, sheet_w, sheet_h, trim=0.0, gap=0.0, rotate=True):
	"""Nest the panes of ONE glass specification. Returns {sheets, unplaced}.

	A sheet is {w, h, pieces: [{id, x, y, w, h, rotated, opening_ref, element}], used_sqm, utilisation_percent}; x and y are measured
	from the corner of the stock sheet (trim included).
	"""
	sheet_w, sheet_h, trim, gap = _f(sheet_w), _f(sheet_h), _f(trim), _f(gap)
	uw, uh = sheet_w - 2 * trim, sheet_h - 2 * trim
	sheets, unplaced = [], []

	def orientations(p):
		out = [(p["w"], p["h"], False)]
		if rotate and abs(p["w"] - p["h"]) > EPS:
			out.append((p["h"], p["w"], True))
		return [o for o in out if o[0] <= uw + EPS and o[1] <= uh + EPS]

	def place(sheet, shelf, o, p):
		w, h, rot = o
		sheet["pieces"].append({
			"id": p["id"], "x": round(trim + shelf["x"], 3), "y": round(trim + shelf["y"], 3), "w": w, "h": h, "rotated": rot,
			"opening_ref": p.get("opening_ref"), "element": p.get("element"),
		})
		shelf["x"] += w + gap

	for p in sorted(pieces, key=lambda p: (-max(p["w"], p["h"]), -min(p["w"], p["h"]), str(p.get("id")))):
		opts = orientations(p)
		if not opts:
			unplaced.append(p)
			continue
		done = False
		for sheet in sheets:
			for shelf in sheet["shelves"]:
				fit = [o for o in opts if o[1] <= shelf["h"] + EPS and shelf["x"] + o[0] <= uw + EPS]
				if fit:
					place(sheet, shelf, min(fit, key=lambda o: (shelf["h"] - o[1], -o[0])), p)
					done = True
					break
			if done:
				break
			room = [o for o in opts if sheet["y_next"] + o[1] <= uh + EPS]
			if room:
				o = min(room, key=lambda o: (o[1], o[0]))
				shelf = {"y": sheet["y_next"], "h": o[1], "x": 0.0}
				sheet["shelves"].append(shelf)
				sheet["y_next"] += o[1] + gap
				place(sheet, shelf, o, p)
				done = True
				break
		if not done:
			sheet = {"w": sheet_w, "h": sheet_h, "pieces": [], "shelves": [], "y_next": 0.0}
			sheets.append(sheet)
			o = min(opts, key=lambda o: (o[1], o[0]))
			shelf = {"y": 0.0, "h": o[1], "x": 0.0}
			sheet["shelves"].append(shelf)
			sheet["y_next"] = o[1] + gap
			place(sheet, shelf, o, p)
	for s in sheets:
		used = sum(q["w"] * q["h"] for q in s["pieces"]) / 1e6
		s["used_sqm"] = round(used, 4)
		s["utilisation_percent"] = round(100.0 * used / (sheet_w * sheet_h / 1e6), 2) if sheet_w and sheet_h else 0.0
		s.pop("shelves")
		s.pop("y_next")
	return {"sheets": sheets, "unplaced": unplaced}


def plan_glass(pieces, specs, trim=0.0, gap=0.0, rotate=True):
	"""Nest every glass specification of an order. specs: {name: {w, h}} stock sheet sizes.

	Returns {sheets, summary, unplaced, warnings}; each sheet carries sheet_no and spec.
	"""
	groups = {}
	for p in pieces:
		groups.setdefault(p["spec"], []).append(p)
	sheets, summary, unplaced, warnings = [], [], [], []
	number = 0
	for spec in sorted(groups):
		size = specs.get(spec) or {}
		w, h = _f(size.get("w")), _f(size.get("h"))
		if w <= 0 or h <= 0:
			warnings.append(f"{spec} has no stock sheet size (set it on the glass specification or in Aluworks Settings)")
			unplaced.extend(groups[spec])
			continue
		res = nest_glass(groups[spec], w, h, trim, gap, rotate)
		for p in res["unplaced"]:
			unplaced.append(p)
			warnings.append(
				f"Opening {p['opening_ref']} {p['element']} ({spec}) is {fmt_mm(p['w'])} x {fmt_mm(p['h'])} mm, larger than the "
				f"{fmt_mm(w - 2 * _f(trim))} x {fmt_mm(h - 2 * _f(trim))} mm usable on a {fmt_mm(w)} x {fmt_mm(h)} mm sheet"
			)
		used = total = 0.0
		for s in res["sheets"]:
			number += 1
			s.update(sheet_no=number, spec=spec)
			sheets.append(s)
			used += s["used_sqm"]
			total += w * h / 1e6
		summary.append({
			"spec": spec, "sheets": len(res["sheets"]), "pieces": sum(len(s["pieces"]) for s in res["sheets"]), "sheet_w": w, "sheet_h": h,
			"used_sqm": round(used, 4), "waste_percent": round(100.0 * (1 - used / total), 2) if total else 0.0,
		})
	return {"sheets": sheets, "summary": summary, "unplaced": unplaced, "warnings": warnings}


def glass_waste_percent(sheets, specs):
	total = sum(_f((specs.get(s["spec"]) or {}).get("w")) * _f((specs.get(s["spec"]) or {}).get("h")) / 1e6 for s in sheets)
	used = sum(s["used_sqm"] for s in sheets)
	return round(100.0 * (1 - used / total), 2) if total else 0.0


def glass_svg(sheets, max_width=420):
	"""One inline SVG per sheet, pieces labelled with their opening."""
	out = []
	for s in sheets:
		scale = max_width / s["w"] if s["w"] else 1
		w, h = round(s["w"] * scale, 1), round(s["h"] * scale, 1)
		parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="border:1px solid #2A0C0F;background:#f4f4f4">']
		for q in s["pieces"]:
			x, y, pw, ph = (round(q["x"] * scale, 1), round(q["y"] * scale, 1), round(q["w"] * scale, 1), round(q["h"] * scale, 1))
			label = html.escape(f"{q.get('opening_ref') or ''}")
			parts.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" fill="#f9dede" stroke="#2A0C0F" stroke-width="0.8"/>')
			if pw > 26 and ph > 12:
				parts.append(f'<text x="{round(x + pw / 2, 1)}" y="{round(y + ph / 2 + 3, 1)}" font-size="9" text-anchor="middle" fill="#2A0C0F">{label}</text>')
		parts.append("</svg>")
		title = html.escape(f"Sheet {s['sheet_no']}: {s['spec']}, {fmt_mm(s['w'])} x {fmt_mm(s['h'])} mm, {s['utilisation_percent']:g}% used, {len(s['pieces'])} pieces")
		out.append(f'<div style="margin:0 0 12px"><div style="font-size:11px;font-weight:600;margin-bottom:2px">{title}</div>{"".join(parts)}</div>')
	return "".join(out)
