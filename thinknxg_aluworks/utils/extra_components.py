"""Extra components: rows added by hand to a configuration or a template.

The calculated rows are rebuilt every time the configuration or template is saved; extra rows are kept as they are.
An extra row is a Profile (with a length), Glass (with a width and a height), Hardware or Accessory, with a quantity.
"""

def flt(value):
	try:
		return float(value or 0)
	except (TypeError, ValueError):
		return 0.0


def _(text):
	"""Translated when running in thinkNXG; the plain text otherwise (the pure unit tests)."""
	try:
		from frappe import _ as translate
	except ImportError:
		return text
	return translate(text)


KINDS = ("Profile", "Glass", "Hardware", "Accessory")
EXTRA_ELEMENT = "Extra"
KEEP = ("configuration_title", "colour_finish", "finish_type", "finish_rate", "finish_basis", "finish_rate_source")


def is_extra(row):
	"""A row added by hand: flagged, or a row with no element (the calculation always gives one)."""
	return bool(row.get("is_extra")) or not (row.get("element") or "").strip()


def extra_rows(rows):
	"""The extra rows of a Components table (documents or dicts), as dicts."""
	return [r.as_dict() if hasattr(r, "as_dict") else dict(r) for r in rows or [] if is_extra(r)]


def prepare(row, n, profile=None, hardware=None):
	"""([the finished row], [problems]) for one extra row. `profile` / `hardware`: the master record of the row's profile / hardware (a dict)."""
	out, errors = dict(row), []
	kind = (row.get("component_kind") or "").strip()
	where = _("Extra component {0}").format(n)
	if kind not in KINDS:
		return out, [_("{0}: choose the kind (Profile, Glass, Hardware or Accessory)").format(where)]
	if flt(row.get("qty")) <= 0:
		errors.append(_("{0}: the quantity must be greater than zero").format(where))
	out.update(is_extra=1, element=EXTRA_ELEMENT, panel_no=0, panel_type=None, component_kind=kind, resolved=1, note=None, cut_angle=row.get("cut_angle"))
	for key in ("profile", "hardware", "item", "length_mm", "width_mm", "height_mm", "area_sqm", "profile_role"):
		if key not in KEEP:
			out[key] = None if key in ("profile", "hardware", "item", "profile_role") else 0
	if kind == "Profile":
		if not row.get("profile"):
			errors.append(_("{0}: choose the profile").format(where))
		if flt(row.get("length_mm")) <= 0:
			errors.append(_("{0}: the length must be greater than zero").format(where))
		rec = profile or {}
		out.update(profile=row.get("profile"), length_mm=flt(row.get("length_mm")), item=rec.get("item"), profile_role=rec.get("profile_role"))
		out["description"] = row.get("description") or rec.get("profile_code") or row.get("profile")
	elif kind == "Glass":
		w, h = flt(row.get("width_mm")), flt(row.get("height_mm"))
		if w <= 0 or h <= 0:
			errors.append(_("{0}: the glass width and height must be greater than zero").format(where))
		out.update(width_mm=w, height_mm=h, area_sqm=round(w * h / 1e6, 4))
		out["description"] = row.get("description") or _("Glass")
	elif kind == "Hardware":
		if not row.get("hardware"):
			errors.append(_("{0}: choose the hardware").format(where))
		rec = hardware or {}
		out.update(hardware=row.get("hardware"), item=rec.get("item"))
		out["description"] = row.get("description") or rec.get("hardware_code") or row.get("hardware")
	else:
		if not row.get("item"):
			errors.append(_("{0}: choose the item").format(where))
		out.update(item=row.get("item"))
		out["description"] = row.get("description") or row.get("item")
	out["calc_qty"], out["qty_edited"] = out.get("qty"), 0
	return out, errors


def finish(rows):
	"""The extra rows made ready to save: each checked against its masters. Throws with every problem found."""
	import frappe

	done, problems = [], []
	for n, row in enumerate(rows, 1):
		profile = frappe.db.get_value("NXG Profile Master", row.get("profile"), ["profile_code", "profile_role", "item"], as_dict=True) if row.get("profile") else None
		hardware = frappe.db.get_value("NXG Hardware Master", row.get("hardware"), ["hardware_code", "item"], as_dict=True) if row.get("hardware") else None
		out, errors = prepare(row, n, profile, hardware)
		done.append(out)
		problems.extend(errors)
	if problems:
		frappe.throw("<br>".join(problems), title=_("Extra Component Error"))
	return done


def add_to_summary(summary, rows):
	"""The totals of a configuration, including its extra rows."""
	summary = dict(summary)
	summary["total_components"] = (summary.get("total_components") or 0) + len(rows)
	summary["profile_length_m"] = round((summary.get("profile_length_m") or 0) + sum(flt(r.get("length_mm")) * flt(r.get("qty")) for r in rows if r.get("component_kind") == "Profile") / 1000.0, 3)
	summary["glass_area_sqm"] = round((summary.get("glass_area_sqm") or 0) + sum(flt(r.get("area_sqm")) * flt(r.get("qty")) for r in rows if r.get("component_kind") == "Glass"), 3)
	return summary
