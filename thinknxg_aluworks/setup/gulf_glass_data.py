"""Glass specifications for the Gulf Extrusions systems (pure data, no frappe import).

Glass thickness limits come from the system catalogues:
  Hinged 45 and Hinged 45 Door	4 to 28 mm	  (catalogue: standard or insulating glass from 4 to 28 mm)
  TB 600 and TB 600 Door		  18 to 38 mm	 (catalogue: standard or insulating ranges from 18 to 38 mm)
  Vortex 70 and Curtain Wall 50   6 to 32 mm	  (catalogue: glass thickness range between 6 mm and 32 mm)
  TB 105 and Montana 120		  24 mm units	 (the catalogue rubbers hold a 24 mm double glazed unit)
  Sliding 105/125				 not stated	  (no limit set)
Prices are not in the catalogues, so every specification is created with a zero purchase rate.
"""

PREFIX = "GE "
ITEM_PREFIX = "GE-GL-"
ITEM_GROUP = "Glass"
ITEM_UOM = "Square Meter"
SHEET_MM = (6000, 3210)  # jumbo float sheet; the Gulf catalogues give no glass sheet size, so this is the usual size to confirm
LIMITS = {
	"Sliding 105/125": None,
	"TB 105 Sliding": (24, 24),
	"Montana TB 120 Sliding": (24, 24),
	"Hinged 45": (4, 28),
	"Hinged 45 Door": (4, 28),
	"TB 600": (18, 38),
	"TB 600 Door": (18, 38),
	"Vortex 70": (6, 32),
	"Vortex 70 Kit B": (6, 32),
	"Curtain Wall 50": (6, 32),
}

# name, glass type, composition ("" for plain float), thickness
SINGLE = [(f"Clear Float {t} mm", "Clear", "", t) for t in (4, 5, 6, 8, 10, 12)]
SINGLE += [(f"Toughened {t} mm", "Toughened", f"{t}T", t) for t in (4, 5, 6, 8, 10, 12)]
SINGLE += [(f"Laminated {t}.38 mm", "Laminated", f"{t}.38L", t + 0.38) for t in (6, 8, 10, 12)]
IGU_AIR = ["4T+10A+4T", "4T+12A+4T", "5T+12A+5T", "4T+16A+4T", "5T+14A+5T", "6T+12A+6T", "6T+16A+6T", "8T+12A+8T",
		   "6T+20A+6T", "8T+16A+8T", "4T+20A+8T", "8T+20A+8T"]
IGU_ARGON = ["4T+16Ar+4T", "6T+12Ar+6T", "6T+16Ar+6T", "8T+16Ar+8T"]

SPECS = []  # (spec_name, glass_type, composition, thickness_mm, spacer, gas_fill, interlayer_mm)
for name, kind, comp, thick in SINGLE:
	SPECS.append((PREFIX + name, kind, comp, thick, "", "", 0.38 if kind == "Laminated" else 0))
for comp in IGU_AIR:
	SPECS.append((f"{PREFIX}IGU {comp}", "Double Glazing (IGU)", comp, 0, "Aluminium", "Air", 0))
for comp in IGU_ARGON:
	SPECS.append((f"{PREFIX}IGU {comp}", "Double Glazing (IGU)", comp, 0, "Warm-edge", "Argon", 0))
NAMES = [s[0] for s in SPECS]


def item_code(spec_name):
	"""GE-GL-IGU-4T-20A-8T for the specification GE IGU 4T+20A+8T."""
	import re
	return ITEM_PREFIX + re.sub(r"[^A-Z0-9]+", "-", spec_name[len(PREFIX):].upper()).strip("-")


def total_thickness(spec):
	"""Thickness of a specification in mm, from its composition when it has one."""
	from thinknxg_aluworks.utils.glass import parse_composition
	return parse_composition(spec[2]).total_thickness_mm if spec[2] else float(spec[3])


def fits(spec, system_key):
	limit = LIMITS[system_key]
	return True if limit is None else limit[0] <= total_thickness(spec) <= limit[1]


def specs_for(system_key):
	return [s for s in SPECS if fits(s, system_key)]
