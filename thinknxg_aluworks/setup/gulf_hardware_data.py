"""Hardware Masters for the Gulf Extrusions operating hardware (pure data, no frappe import).

Each master points at the Item that the calculation rules already use as an accessory line, so the rule quantities do not
change. The catalogues give no load ratings for any of these pieces, so RATINGS is empty and every Rated Sash Weight is 0
(meaning not known: no weight warning is raised). Fill RATINGS from Gulf Extrusions' technical data, or type the rating
on the Hardware Master, and the calculator warns when a sash is heavier than the rating.
"""

from thinknxg_aluworks.setup.gulf_accessories_data import ACCESSORIES, ITEM_PREFIX

BRAND = "Gulf Extrusions"

# catalogue reference -> (hardware type, usage basis)
TYPES = {
	"GUXSDR0100": ("Roller", "Per Sash"),
	"NED-105": ("Roller", "Per Sash"),
	"ROLLER-20517-1": ("Roller", "Per Sash"),
	"GUXPCM0100": ("Handle", "Per Sash"),
	"FLUSH-HANDLE": ("Handle", "Per Sash"),
	"HANDLE-20519": ("Handle", "Per Sash"),
	"HA-45": ("Handle", "Per Sash"),
	"600.16.020": ("Handle", "Per Sash"),
	"600.16.021": ("Handle", "Per Sash"),
	"GUXBSM0100": ("Lock", "Per Sash"),
	"GE-LOCKING-SYSTEM": ("Lock", "Per Sash"),
	"HI-45": ("Hinge", "Per Sash"),
	"600.16.026": ("Hinge", "Per Sash"),
	"GE-STAY-ARM": ("Stay", "Per Sash"),
	"600.16.040": ("Other", "Per Sash"),
	"HOS-503": ("Accessory", "Per Sash"),
	"SCR-20": ("Screw", "Per Sash"),
}
# catalogue reference -> rated sash weight in kg; only figures from Gulf Extrusions' own data belong here
RATINGS = {}

HARDWARE = [(ref, name, *TYPES[ref]) for ref, name, _unit, kind in ACCESSORIES if kind == "Hardware"]


def item_code(ref):
	return ITEM_PREFIX + ref
