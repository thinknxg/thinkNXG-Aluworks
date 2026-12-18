"""Pure helpers for the Gulf Extrusions library (no frappe import, so they can be unit tested)."""

import csv
import os

CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "gulf_extrusions_profiles.csv")
BRAND = "Gulf Extrusions"
SUPPLIER = "Gulf Extrusions Co. LLC"
ITEM_GROUP = "Aluminium Profiles"
ITEM_PREFIX = "GE-"
STANDARD_LENGTH_MM = 6000  # the catalogues do not state the bar length; 6 m is the usual extrusion bar
ROLES = ("Frame", "Sash", "Mullion", "Transom", "Interlock", "Track", "Bead", "Gasket", "Cover Profile", "Adapter",
		 "Reinforcement", "Stile", "Rail", "Moulding", "Other")

# catalogue name (as in the CSV "systems" column) -> the system and series created for it
SYSTEMS = (
	{"key": "Sliding 105/125", "system_name": "Gulf Sliding 105-125", "series_code": "GE-SL105", "series_name": "Gulf Sliding 105/125", "category": "Window", "operation": "Sliding", "thermal_break": 0, "depth": 105},
	{"key": "TB 105 Sliding", "system_name": "Gulf TB 105 Sliding", "series_code": "GE-TB105", "series_name": "Gulf Thermal Break Sliding 105", "category": "Window", "operation": "Sliding", "thermal_break": 1, "depth": 105},
	{"key": "Montana TB 120 Sliding", "system_name": "Gulf Montana TB 120 Sliding", "series_code": "GE-MT120", "series_name": "Gulf Montana Thermal Break Sliding 120", "category": "Window", "operation": "Sliding", "thermal_break": 1, "depth": 120},
	{"key": "Hinged 45", "system_name": "Gulf Hinged 45", "series_code": "GE-HG45", "series_name": "Gulf Hinged 45", "category": "Window", "operation": "Casement", "thermal_break": 0, "depth": 45},
	{"key": "TB 600", "system_name": "Gulf TB 600 Hinged", "series_code": "GE-TB600", "series_name": "Gulf Thermal Break Hinged 600", "category": "Window", "operation": "Casement", "thermal_break": 1, "depth": 60},
	{"key": "Vortex 70", "system_name": "Gulf Vortex 70 Curtain Wall", "series_code": "GE-VX70", "series_name": "Gulf Vortex 70", "category": "Curtain Wall", "operation": "Fixed", "thermal_break": 0, "depth": 70},
	{"key": "Vortex 70 Kit B", "system_name": "Gulf Vortex 70 Kit B Curtain Wall", "series_code": "GE-VX70B", "series_name": "Gulf Vortex 70 Kit B", "category": "Curtain Wall", "operation": "Fixed", "thermal_break": 0, "depth": 70},
	{"key": "Curtain Wall 50", "system_name": "Gulf Curtain Wall 50", "series_code": "GE-CW50", "series_name": "Gulf Curtain Wall CW 50", "category": "Curtain Wall", "operation": "Fixed", "thermal_break": 0, "depth": 50},
	{"key": "Hinged 45 Door", "system_name": "Gulf Hinged 45 Door", "series_code": "GE-HG45D", "series_name": "Gulf Hinged 45 Door", "category": "Door", "operation": "Casement", "thermal_break": 0, "depth": 45},
	{"key": "TB 600 Door", "system_name": "Gulf TB 600 Door", "series_code": "GE-TB600D", "series_name": "Gulf Thermal Break Hinged 600 Door", "category": "Door", "operation": "Casement", "thermal_break": 1, "depth": 60},
)

# Door systems share their dies with the window systems; these are the profiles on the catalogue door 3D pages.
DOOR_CODES = {
	"Hinged 45 Door": "12985 10692 13126 13006 10077 14689 10464 10296 12865".split(),
	"TB 600 Door": "20211 20213 20227 10372 22313 09006 10300 12871 12922 12865 22317 20208 10296".split(),
}
SYSTEM_BY_KEY = {s["key"]: s for s in SYSTEMS}
ORDER = [s["key"] for s in SYSTEMS]


# Role corrections made after 1.33.0. apply_roles moves a master from the first role to the second, once, and never
# touches a master that has any other role (so a role you chose yourself stays).
REPAIRS = (
	# the words "Used With Umbrellas Frame Profile" on the sash pages made the first extraction call these Frame
	("Frame", "Sash", "09910 10485 11279 12537 12538 12740 13011 13013 13025 13405 13955 14433 14434 14435 14464 14465 14466 14519 14520 14655 14656 14657 21110 21227".split()),
	("Frame", "Interlock", ["13012"]),
	# labelled Transom on the Vortex 70 3D pages
	("Mullion", "Transom", ["14128", "13510"]),
	# 10077 is the Hinged 45 door threshold
	("Rail", "Other", ["10077"]),
	# drawn as the "Mullion Section for fixed top" (Montana detail B4)
	("Interlock", "Mullion", ["20505"]),
	# labelled "Curtain Wall Sash Profile" on the Curtain Wall 50 profile pages
	("Frame", "Sash", ["13212", "13213", "13913", "13640", "15907"]),
)


def row_systems(row):
	"""The system keys a CSV row belongs to, in catalogue order."""
	keys = [k.strip() for k in row["systems"].split(";") if k.strip()]
	keys += [k for k, codes in DOOR_CODES.items() if row["profile_code"] in codes]
	return sorted(keys, key=ORDER.index)


def item_code(profile_code):
	return ITEM_PREFIX + profile_code


def read_rows(path=None):
	with open(path or CSV_PATH, newline="", encoding="utf-8") as fh:
		return list(csv.DictReader(fh))


def description(row):
	text = "Gulf Extrusions " + row["profile_code"] + " - " + row["systems"]
	if row.get("child_profiles"):
		text += " (thermal break: " + row["child_profiles"] + ")"
	if str(row.get("needs_review")) == "1":
		text += " [check role]"
	return text[:140]
