"""Database-backed estimating: loads one enquiry's openings, approved configurations and masters, then calls the pure engine."""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from thinknxg_aluworks.estimation.costing import build_estimate, default_lump_rates, index_rates, override_key, pick_process, profile_wastage_for

COMPONENT_FIELDS = [
	"element", "panel_no", "component_kind", "profile_role", "description", "qty", "length_mm", "width_mm", "height_mm",
	"area_sqm", "profile", "hardware", "item",
]


def attach_finish_rates(components, cfg):
	"""Put the finish, finish type, rate, basis and where the rate came from on every profile row of a configuration's components
	(dicts or child rows). The rate is the newest submitted cost sheet's, so a change on the sheet shows up the next time the form is opened or saved."""
	from thinknxg_aluworks.estimation.costing import FINISH_COMPONENT_KEYS, component_finish

	profiles = [c for c in components if c.get("component_kind") == "Profile"]
	if not profiles:
		return
	company = cfg.get("company") or (frappe.db.get_value("NXG Project Opening", cfg["project_opening"], "company") if cfg.get("project_opening") else None)
	sheet = default_cost_sheet(company) if company else None
	finish = cfg.get("colour_finish")
	records = _by_name("NXG Profile Master", [c.get("profile") for c in profiles], ["profile_role", "colour_finish"])
	names = {finish} | {r.get("colour_finish") for r in records.values()}
	types = {r["name"]: r["finish_type"] for r in frappe.get_all("NXG Colour Finish", filters={"name": ["in", [n for n in names if n]]}, fields=["name", "finish_type"])}
	rows = {}
	if sheet and finish:
		for r in frappe.get_all("NXG Cost Sheet Finish Rate", filters={"parent": sheet, "parenttype": "NXG Cost Sheet", "colour_finish": finish}, fields=["profile_role", "rate_basis", "rate"]):
			rows[(finish, r.profile_role or "")] = {"rate": r.rate, "basis": r.rate_basis}
	for c in profiles:
		rec = records.get(c.get("profile")) or {}
		info = component_finish(finish, types.get(finish), rec.get("colour_finish"), c.get("profile_role") or rec.get("profile_role"), rows, sheet, types)
		c.update({k: info[k] for k in FINISH_COMPONENT_KEYS})


def exchange_rate(from_currency, to_currency, on_date):
	"""thinkNXG ERP exchange rate on a date: 1 for the same currency, 0 when none is recorded."""
	if not from_currency or not to_currency:
		return 0.0
	if from_currency == to_currency:
		return 1.0
	from erpnext.setup.utils import get_exchange_rate

	return flt(get_exchange_rate(from_currency, to_currency, on_date))


def default_cost_sheet(company, on_date=None):
	"""Newest submitted cost sheet of the company that is valid on the date."""
	rows = frappe.get_all(
		"NXG Cost Sheet",
		filters={"company": company, "docstatus": 1, "valid_from": ["<=", getdate(on_date)]},
		fields=["name"], order_by="valid_from desc, creation desc", limit_page_length=1,
	)
	return rows[0].name if rows else None


def _child_rows(parent_doctype, child_doctype, parents, fields):
	if not parents:
		return []
	t = frappe.qb.DocType(child_doctype)
	q = frappe.qb.from_(t).select(t.parent, *[t[f] for f in fields]).where(t.parent.isin(list(parents))).where(t.parenttype == parent_doctype)
	return q.orderby(t.parent).orderby(t.idx).run(as_dict=True)


def _by_name(doctype, names, fields):
	names = [n for n in set(names) if n]
	if not names:
		return {}
	return {r["name"]: r for r in frappe.get_all(doctype, filters={"name": ["in", names]}, fields=["name", *fields], limit_page_length=0)}


def load_inputs(enquiry):
	"""Active openings of the enquiry, with the approved configuration (and its components) of each."""
	openings = frappe.get_all(
		"NXG Project Opening", filters={"enquiry": enquiry, "status": "Active"},
		fields=["name", "opening_ref", "opening_series", "building", "floor", "room", "quantity", "active_configuration"], order_by="opening_ref asc, creation asc", limit_page_length=0,
	)
	cfg_rows = _by_name(
		"NXG Product Configuration", [o.active_configuration for o in openings],
		["title", "status", "product_system", "colour_finish", "glass_specification", "width_mm", "height_mm", "version"],
	)
	for o in openings:
		cfg = cfg_rows.get(o.active_configuration)
		if not cfg or cfg.status != "Approved":
			o["configuration"] = None
		else:
			o["configuration"] = cfg.name
	approved = [o["configuration"] for o in openings if o["configuration"]]
	comps = {}
	for r in _child_rows("NXG Product Configuration", "NXG Configuration Component", approved, COMPONENT_FIELDS):
		comps.setdefault(r.pop("parent"), []).append(r)
	systems = _by_name("NXG Product System", [cfg_rows[n]["product_system"] for n in approved], ["material_technology", "default_wastage_percent"])
	settings = frappe.get_cached_doc("NXG Aluworks Settings").as_dict()
	configs = {}
	for name in approved:
		cfg = cfg_rows[name]
		system = systems.get(cfg["product_system"]) or {}
		tech = system.get("material_technology")
		configs[name] = {
			"title": cfg["title"], "technology": tech, "colour_finish": cfg["colour_finish"], "glass_specification": cfg["glass_specification"],
			"width_mm": cfg["width_mm"], "height_mm": cfg["height_mm"],
			"profile_wastage": profile_wastage_for(system.get("default_wastage_percent"), tech, settings), "components": comps.get(name, []),
		}
	refs = {"profile": set(), "hardware": set(), "item": set(), "glass": {c["glass_specification"] for c in configs.values()}, "finish": {c["colour_finish"] for c in configs.values()}}
	for c in configs.values():
		for comp in c["components"]:
			for k in ("profile", "hardware", "item"):
				if comp.get(k):
					refs[k].add(comp[k])
	catalog = {
		"profiles": _by_name("NXG Profile Master", refs["profile"], ["profile_code", "description", "profile_role", "weight_per_metre_kg", "colour_finish", "material_technology"]),
		"hardware": _by_name("NXG Hardware Master", refs["hardware"], ["hardware_code", "description"]),
		"glass": _by_name("NXG Glass Specification", refs["glass"], ["spec_name"]),
		"items": _by_name("Item", refs["item"], ["item_name"]),
		"finishes": _by_name("NXG Colour Finish", refs["finish"], ["finish_type"]),
	}
	return {"openings": [dict(o) for o in openings], "configs": configs, "catalog": catalog}


def tax_percent_for(company):
	"""The VAT rate of the company's Tax Profile, 0 when it has none. Quotations take the same rate from the profile's VAT templates."""
	return flt(frappe.db.get_value("NXG Tax Profile", company, "vat_rate")) if company and frappe.db.exists("NXG Tax Profile", company) else 0.0


def calculate(enquiry, cost_sheet, conversion_rate, overhead_percent, margin_percent, contingency_percent=0, tax_percent=0, project=None):
	"""`project`: the rates of this estimate only - rate_overrides, labour {quantity, rate}, transport {quantity, rate}, opening_rates, contingency_amount."""
	data = load_inputs(enquiry)
	sheet = frappe.get_doc("NXG Cost Sheet", cost_sheet).as_dict()
	return build_estimate({
		**data, "sheet": sheet, "conversion_rate": conversion_rate, "overhead_percent": overhead_percent, "margin_percent": margin_percent,
		"contingency_percent": contingency_percent, "tax_percent": tax_percent, **(project or {}),
	})


def default_project_rates(enquiry, cost_sheet):
	"""The cost sheet's Labour per Opening and Transport per Opening for this enquiry's openings (cost sheet currency)."""
	data = load_inputs(enquiry)
	sheet = frappe.get_doc("NXG Cost Sheet", cost_sheet).as_dict()
	technologies = {c.get("technology") for c in data["configs"].values()}
	return default_lump_rates(index_rates(sheet, 1)["process"], technologies)


def opening_rate_context(enquiry, cost_sheet):
	"""([the cost sheet's Labour / Transport per Opening for each active opening, by its technology], the estimate-wide default).
	Cost sheet currency. Read only: nothing here changes the cost sheet."""
	data = load_inputs(enquiry)
	process = index_rates(frappe.get_doc("NXG Cost Sheet", cost_sheet).as_dict(), 1)["process"]
	rows, technologies = [], set()
	for o in data["openings"]:
		cfg = (data["configs"].get(o.get("configuration")) or {}) if o.get("configuration") else {}
		technologies.add(cfg.get("technology"))
		row = pick_process(process, cfg.get("technology")) or {}
		rows.append({"project_opening": o["name"], "opening_ref": o.get("opening_ref"), "opening_series": o.get("opening_series"),
					 "labour_per_opening": flt(row.get("labour_per_opening")), "transport_per_opening": flt(row.get("transport_per_opening"))})
	return rows, default_lump_rates(process, technologies)


def sheet_rate(cost_sheet, row):
	"""What the cost sheet itself pays for the item of a rate override row (0 when it does not price it)."""
	key = override_key(row)
	if not key:
		return 0.0
	for r in frappe.get_doc("NXG Cost Sheet", cost_sheet).rates:
		if override_key(r.as_dict()) == key:
			return flt(r.rate)
	return 0.0


def configuration_snapshot(enquiry):
	"""{opening: approved configuration} as of now - what an Approved estimate must still match."""
	data = load_inputs(enquiry)
	return {o["name"]: o["configuration"] for o in data["openings"]}
