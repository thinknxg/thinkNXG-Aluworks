"""Gulf Extrusions gaskets, cleats and operating hardware (from the accessories pages of the catalogues).

Each entry becomes an Item (GE-ACC-<ref>) that the calculation rules use as an Accessory line. Gaskets are bought by the
metre, everything else by the piece. Pure data: no frappe import.
"""

ACCESSORY_GROUP = "Aluminium Accessories"
ITEM_PREFIX = "GE-ACC-"

# (reference, name, unit, kind)
ACCESSORIES = (
	# gaskets, linear metres
	("EPDM-20503-3", "EPDM sealing rubber for sash 20503, outward side (24 mm double glazed unit)", "Meter", "Gasket"),
	("EPDM-20503-4", "EPDM sealing rubber for sash 20503, inward side (24 mm double glazed unit)", "Meter", "Gasket"),
	("EPDM-20519", "EPDM sealing U-type rubber for sash 20519 (24 mm double glazed unit)", "Meter", "Gasket"),
	("EPDM-INTERLOCK-20519", "EPDM rubber for interlock 20519", "Meter", "Gasket"),
	("600.13.007", "EPDM sealing rubber for fixed light, inward side (24 mm double glazed unit)", "Meter", "Gasket"),
	("GE-G-010", "Glazing bead gasket (Sliding 105/125)", "Meter", "Gasket"),
	("GE-G-025", "Gasket for the bottom of the door (Hinged 45)", "Meter", "Gasket"),
	("GE-G-034", "EPDM rubber used with sash 13212 (Curtain Wall 50)", "Meter", "Gasket"),
	("600.13.001", "Front glazing rubber, frame and sash (windows and doors)", "Meter", "Gasket"),
	("600.13.003", "Rubber used with the glazing bead", "Meter", "Gasket"),
	("600.13.004", "Outer and inner contact gasket where the sash overlaps the frame", "Meter", "Gasket"),
	("600.13.005", "Central gasket fixed on the frame (windows only)", "Meter", "Gasket"),
	("600.13.006", "Rubber used at the bottom of the hinged door", "Meter", "Gasket"),
	("600.13.008", "Rubber used with the sash", "Meter", "Gasket"),
	# corner cleats, pieces
	("CA-20501", "1.5 mm corner cleat for frame 20501 / 20506", "Nos", "Cleat"),
	("CA-20503", "2.0 mm corner cleat for sash 20503", "Nos", "Cleat"),
	("CA-20517", "1.5 mm corner cleat for frame 20517", "Nos", "Cleat"),
	("CA-20519", "1.75 mm corner cleat for sash 20519", "Nos", "Cleat"),
	# operating hardware and fixings, pieces
	("GUXSDR0100", "Double adjustable roller for sash 20503 (Montana 120)", "Nos", "Hardware"),
	("GUXPCM0100", "PCM standard operating handle (Montana 120)", "Nos", "Hardware"),
	("GUXBSM0100", "BSM manual lock (Montana 120)", "Nos", "Hardware"),
	("HOS-503", "3 mm holding strip for fastening the roller on the sash", "Nos", "Hardware"),
	("SCR-20", "Roller fixing screw M5 x 20 DIN 965 A2", "Nos", "Hardware"),
	("NED-105", "Needle bearing roller in an aluminium channel (Sliding 105/125)", "Nos", "Hardware"),
	("FLUSH-HANDLE", "Flush handle with locking arrangement, counter plate and nib (Sliding 105/125)", "Nos", "Hardware"),
	("ROLLER-20517-1", "Two wheel adjustable carriage (TB 105)", "Nos", "Hardware"),
	("HANDLE-20519", "Inside handle with coupling kit, nib and counter plate (TB 105)", "Nos", "Hardware"),
	("HI-45", "Hinge (Hinged 45)", "Nos", "Hardware"),
	("HA-45", "Handle (Hinged 45)", "Nos", "Hardware"),
	("600.16.020", "Normal handle no. 26 (TB 600)", "Nos", "Hardware"),
	("600.16.021", "Handle no. 26 with lock (TB 600)", "Nos", "Hardware"),
	("600.16.026", "Hinges (TB 600)", "Nos", "Hardware"),
	("600.16.040", "Standard hardware, side hung, without handle (TB 600)", "Nos", "Hardware"),
	("GE-STAY-ARM", "Friction stay arm (Vortex 70 and Curtain Wall 50)", "Nos", "Hardware"),
	("GE-LOCKING-SYSTEM", "Locking system (Vortex 70 and Curtain Wall 50)", "Nos", "Hardware"),
)
BY_REF = {a[0]: a for a in ACCESSORIES}


def item_code(ref):
	return ITEM_PREFIX + ref
