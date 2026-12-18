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
	("GE-G-002", "Front glazing gasket used with the frame and sash glazing bead", "Meter", "Gasket"),
	("GE-G-011", "Glazing bead gasket", "Meter", "Gasket"),
	("GE-G-013", "Outer contact gasket where sash and frame are in the same plane (Hinged 45)", "Meter", "Gasket"),
	("GE-G-018", "Central gasket fixed on the frame (Hinged 45)", "Meter", "Gasket"),
	("EPDM-20517", "EPDM rubber gasket for frame 20517 and 20518 (TB 105)", "Meter", "Gasket"),
	("EPDM-20501-1", "EPDM filler rubber for frame 20501 / 20502 and 20508 (Montana 120)", "Meter", "Gasket"),
	("CW70-RUB-2", "EPDM central gasket (Vortex 70)", "Meter", "Gasket"),
	("CW70-RUB-3", "EPDM rubber used with mullion and transom (Vortex 70)", "Meter", "Gasket"),
	("GE-G-055", "EPDM rubber used with mullion and transom (Curtain Wall 50)", "Meter", "Gasket"),
	("GE-G-033", "EPDM rubber used with the pressure plate (Curtain Wall 50)", "Meter", "Gasket"),
	# brushes, linear metres
	("BRUSH-3MM", "3.0 mm normal brush for sash and interlock", "Meter", "Brush"),
	("BRUSH-10MM", "10 mm fin type brush for sash profile and fly screen profile (6.5-6.8 wide)", "Meter", "Brush"),
	("BRUSH-4MM", "4.0 mm normal brush for swing doors", "Meter", "Brush"),
	("THERMAL-STRIP-TB105", "Polyamide thermal strip (TB 105; width and reference not stated in the catalogue)", "Meter", "Thermal Strip"),
	("CW70-RUB-4", "Thermal strip (Vortex 70)", "Meter", "Thermal Strip"),
	("GE-I-01", "Thermal strip (Vortex 70)", "Meter", "Thermal Strip"),
	("GE-I-02", "Thermal strip (Vortex 70; printed GE-1-02 in the catalogue)", "Meter", "Thermal Strip"),
	# screws, pieces
	("SCR-19", "Screw B 4.2 x 19 DIN 7982 A2, labyrinth and interlock fastening", "Nos", "Fastener"),
	("SCR-32", "Screw B 4.2 x 32 DIN 7981 A2, sash corner assembly", "Nos", "Fastener"),
	("SCR-45", "Screw B 4.2 x 45 DIN 7981 A2, sash corner assembly", "Nos", "Fastener"),
	# end caps, deflectors and drainage valves, pieces
	("BEC-13012", "Plastic end cap, bottom of interlock profile 13012", "Nos", "Fitting"),
	("TEC-13012", "Plastic end cap, top of interlock profile 13012", "Nos", "Fitting"),
	("SUC-120", "Drainage valve (Sliding 105/125 and Montana 120)", "Nos", "Fitting"),
	("SUP-120", "Deflector (Sliding 105/125 and Montana 120)", "Nos", "Fitting"),
	("SUC-45", "Drainage valve (Hinged 45)", "Nos", "Fitting"),
	("SUP-45", "Deflector (Hinged 45)", "Nos", "Fitting"),
	("BRUSH-8MM", "8.0 mm normal brush for interlock 22153 / 22157 and dust proof profiles 22414 and 10657", "Meter", "Brush"),
	("EPDM-20503-1", "EPDM rubber for interlock profiles 20503 and 22153 (Montana 120)", "Meter", "Gasket"),
	("GE-G-012", "Inner gasket fixed onto the sash profile (Hinged 45)", "Meter", "Gasket"),
	("THERMAL-STRIP-16MM", "16 mm polyamide thermal strip (no catalogue reference; Montana 120 and TB 600)", "Meter", "Thermal Strip"),
	("SCR-60", "Screw B 4.8 x 60 DIN 7981 A2, top fixed frame and door bottom frame", "Nos", "Fastener"),
	("BEC-22153", "Plastic end cap, top or bottom of interlock profile 22153", "Nos", "Fitting"),
	("ENDCAP-25592", "Plastic end cap, top or bottom of interlock profile 25592 (TB 105; no catalogue reference)", "Nos", "Fitting"),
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
