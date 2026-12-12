"""Static data of the UAE demo. Every company, person, plate and tax number here is fictional.

Prices are AED, illustrative market-level figures, not a supplier catalogue.
"""

COMPANY = {
	"name": "Gulf Glass and Aluminium LLC", "abbr": "GGA", "trn": "100245678900003",
	"address": {"line1": "Warehouse 14, Street 8, Al Quoz Industrial Area 3", "city": "Dubai", "state": "Dubai", "pincode": ""},
	"phone": "+971 4 555 0142", "email": "projects@example.com",
}

PASSWORD = "Demo@2026#Gga"

# key: (full name, email, [roles])
USERS = {
	"sales": ("Layla Hassan", "layla.hassan@example.com", ["Sales Executive", "Sales User"]),
	"sales_mgr": ("Omar Al Farsi", "omar.alfarsi@example.com", ["Sales Manager", "Sales User", "Sales Master Manager"]),
	"survey": ("Rashid Khan", "rashid.khan@example.com", ["Survey Engineer"]),
	"design": ("Maria Santos", "maria.santos@example.com", ["Design Engineer"]),
	"estimator": ("Faisal Mahmood", "faisal.mahmood@example.com", ["Estimation Engineer"]),
	"costing": ("Priya Nair", "priya.nair@example.com", ["Costing Manager"]),
	"purchase": ("Khalid Al Mazrouei", "khalid.almazrouei@example.com", ["Purchase Manager", "Purchase User", "Stock User", "Item Manager"]),
	"store": ("Joseph Mathew", "joseph.mathew@example.com", ["Store Manager", "Stock User", "Stock Manager", "Sales User"]),
	"planner": ("Ahmed Siddiqui", "ahmed.siddiqui@example.com", ["Production Planner", "Stock User", "Sales User"]),
	"supervisor": ("Ravi Kumar", "ravi.kumar@example.com", ["Production Supervisor", "Stock User", "Sales User"]),
	"operator": ("Sanjay Patel", "sanjay.patel@example.com", ["Machine Operator", "Sales User"]),
	"qc": ("Noura Al Ketbi", "noura.alketbi@example.com", ["Quality Inspector"]),
	"install": ("Mohammed Yusuf", "mohammed.yusuf@example.com", ["Installation Supervisor", "Sales User", "Stock User"]),
	"service": ("Danilo Reyes", "danilo.reyes@example.com", ["Service Engineer", "Sales User"]),
	"pm": ("Sara Al Hammadi", "sara.alhammadi@example.com", ["Project Manager", "Sales User", "Stock User"]),
	"accounts": ("Anitha Joseph", "anitha.joseph@example.com", ["Accounts User", "Accounts Manager", "Sales User", "Purchase User", "Stock User"]),
	"mgmt": ("Hamad Al Nuaimi", "hamad.alnuaimi@example.com", ["Management User"]),
}

FINISHES = [
	# name, type, applies, RAL, hex, AED per kg of profile (coating)
	("White RAL 9016 Powder Coat", "Powder Coating", "Aluminium", "RAL 9016", "#F1F0EA", 3.2),
	("Anthracite RAL 7016 Powder Coat", "Powder Coating", "Aluminium", "RAL 7016", "#383E42", 3.8),
	("Black Matt RAL 9005 Powder Coat", "Powder Coating", "Aluminium", "RAL 9005", "#0A0A0A", 3.9),
	("Bronze Anodised", "Anodizing", "Aluminium", "", "#6B4F3A", 5.5),
	("Natural Silver Anodised", "Anodizing", "Aluminium", "", "#C0C0C0", 4.8),
	("Oak Wood Grain Foil", "Lamination", "Aluminium", "", "#A67B4B", 6.8),
]

# key: (system name, category, operation, series code, min_w, max_w, min_h, max_h, max sash kg, wastage %)
SYSTEMS = {
	"S100": ("S100 Sliding Window", "Window", "Sliding", "S100", 800, 3600, 600, 2400, 90, 6),
	"C60": ("C60 Casement Window", "Window", "Casement", "C60", 400, 2400, 500, 2200, 45, 6),
	"SD150": ("SD150 Sliding Door", "Door", "Sliding", "SD150", 1500, 4500, 2000, 2700, 150, 6),
	"SF50": ("SF50 Shopfront Framing", "Shopfront", "Fixed", "SF50", 1000, 6000, 1500, 3500, 0, 5),
	"H70": ("H70 Hinged Door", "Door", "French", "H70", 700, 2200, 1900, 2700, 80, 6),
}

# code, system, role, description, kg/m, width, depth, wall mm
PROFILES = [
	("S100-F01", "S100", "Frame", "S100 outer frame, 2-track", 1.42, 100, 50, 1.6),
	("S100-S01", "S100", "Sash", "S100 sash stile", 1.08, 50, 30, 1.4),
	("S100-S02", "S100", "Sash", "S100 sash rail", 0.96, 50, 30, 1.4),
	("S100-I01", "S100", "Interlock", "S100 interlock", 0.82, 40, 30, 1.4),
	("S100-B01", "S100", "Bead", "S100 glazing bead", 0.31, 20, 14, 1.2),
	("C60-F01", "C60", "Frame", "C60 outer frame", 1.36, 60, 50, 1.7),
	("C60-S01", "C60", "Sash", "C60 casement sash", 1.22, 66, 56, 1.7),
	("C60-M01", "C60", "Mullion", "C60 mullion", 1.51, 70, 50, 1.8),
	("C60-B01", "C60", "Bead", "C60 glazing bead", 0.28, 20, 14, 1.2),
	("SD150-F01", "SD150", "Frame", "SD150 heavy frame, 3-track", 2.15, 150, 70, 2.0),
	("SD150-S01", "SD150", "Sash", "SD150 sash stile", 1.74, 70, 40, 1.8),
	("SD150-S02", "SD150", "Sash", "SD150 sash rail", 1.58, 70, 40, 1.8),
	("SD150-I01", "SD150", "Interlock", "SD150 interlock", 1.18, 50, 40, 1.8),
	("SF50-F01", "SF50", "Frame", "SF50 outer frame", 1.65, 50, 100, 2.0),
	("SF50-M01", "SF50", "Mullion", "SF50 mullion", 1.92, 50, 100, 2.0),
	("SF50-T01", "SF50", "Transom", "SF50 transom", 1.74, 50, 80, 2.0),
	("SF50-B01", "SF50", "Bead", "SF50 pressure bead", 0.34, 50, 14, 1.4),
	("H70-F01", "H70", "Frame", "H70 door frame", 1.88, 70, 55, 2.0),
	("H70-L01", "H70", "Stile", "H70 leaf stile", 2.02, 70, 50, 2.0),
	("H70-L02", "H70", "Rail", "H70 leaf rail", 2.46, 70, 50, 2.0),
	("H70-B01", "H70", "Bead", "H70 glazing bead", 0.30, 22, 15, 1.2),
]
PROFILE_BAR_MM = 6000
PROFILE_RM_RATE_KG = 15.5  # mill cost per kg used for stock valuation
PROFILE_COST_RATE_KG = 17.0  # cost-sheet rate per kg

# code, type, description, usage, max sash kg, purchase rate AED, stock uom
HARDWARE = [
	("HW-RLR-S100", "Roller", "Twin-wheel roller, S100 (per piece)", "Per Sash", 90, 14.0, "Nos"),
	("HW-HDL-S100", "Handle", "Sliding handle with hook lock, S100", "Per Sash", 0, 26.0, "Nos"),
	("HW-BRS-S100", "Brush Seal", "Brush weather seal 5 mm", "Per Opening", 0, 1.8, "Meter"),
	("HW-STY-C60", "Stay", "Friction stay 300 mm, C60", "Per Sash", 45, 34.0, "Nos"),
	("HW-HDL-C60", "Handle", "Casement handle, C60", "Per Sash", 0, 22.0, "Nos"),
	("HW-RLR-SD150", "Roller", "Heavy roller 120 kg, SD150", "Per Sash", 150, 62.0, "Nos"),
	("HW-LCK-SD150", "Lock", "Hook lock, SD150", "Per Sash", 0, 48.0, "Nos"),
	("HW-HDL-SD150", "Handle", "Pull handle 400 mm, SD150", "Per Sash", 0, 55.0, "Nos"),
	("HW-CLT-SF50", "Corner Cleat", "Corner cleat, SF50", "Per Opening", 0, 3.5, "Nos"),
	("HW-HNG-H70", "Hinge", "3D adjustable hinge, H70", "Per Sash", 80, 38.0, "Nos"),
	("HW-MPL-H70", "Multipoint Lock", "Multipoint lock, H70", "Per Sash", 0, 185.0, "Nos"),
	("HW-HDL-H70", "Handle", "Lever handle set, H70", "Per Sash", 0, 95.0, "Nos"),
]

# code, description, uom, purchase rate AED
ACCESSORIES = [
	("ACC-SIL-NEU", "Neutral cure silicone, 600 ml sausage", "Nos", 14.0),
	("ACC-ANC-M8", "Fixing anchor M8 x 100", "Nos", 2.4),
	("ACC-PUF-750", "PU foam 750 ml", "Nos", 19.0),
	("ACC-BKR-10", "Backer rod 10 mm", "Meter", 0.6),
	("ACC-STB-GL", "Glass setting blocks (pair)", "Nos", 1.6),
	("ACC-GSK-EPDM", "EPDM glazing gasket", "Meter", 2.2),
]

# name, type, composition, thickness, panes, tempered, laminated, interlayer, kg/m2, AED/m2, spacer, gas
GLASS = [
	("Clear Float 6 mm", "Clear", "", 6, 1, 0, 0, 0, 15, 38.0, "", ""),
	("Tinted Grey 6 mm", "Tinted", "", 6, 1, 0, 0, 0, 15, 52.0, "", ""),
	("Tempered Clear 6 mm", "Toughened", "6T", 6, 1, 1, 0, 0, 15, 78.0, "", ""),
	("Laminated 6.38 mm", "Laminated", "6.38L", 6.38, 1, 0, 1, 0.38, 16, 125.0, "", ""),
	("IGU 6T+12A+6T Clear", "Double Glazing (IGU)", "6T+12A+6T", 24, 2, 1, 0, 0, 30, 205.0, "Aluminium", "Air"),
	("IGU Low-E 6T+12Ar+6T", "Double Glazing (IGU)", "6T+12Ar+6T", 24, 2, 1, 0, 0, 30, 265.0, "Warm-edge", "Argon"),
	("Reflective Blue 6 mm Tempered", "Reflective", "6T", 6, 1, 1, 0, 0, 15, 95.0, "", ""),
]
GLASS_SHEET_MM = (6000, 3210)

# Cost sheet
OVERHEAD_PCT, MARGIN_PCT, GLASS_WASTAGE_PCT = 10, 25, 7
PROCESS_RATES = {"fabrication_per_sqm": 55, "fabrication_per_opening": 30, "installation_per_sqm": 85, "installation_per_opening": 65}

SUPPLIERS = [
	("Emirates Extrusion Trading LLC", "Aluminium extrusions", "Jebel Ali Free Zone, Dubai", "100312345600003"),
	("Gulf Float Glass Trading LLC", "Glass", "Industrial Area 11, Sharjah", "100398765400003"),
	("Al Qasimi Hardware and Fittings LLC", "Hardware", "Industrial Area 6, Sharjah", "100376543200003"),
	("Dubai Sealants and Consumables Trading LLC", "Consumables", "Al Quoz 2, Dubai", "100354321000003"),
	("Sharjah Powder Coating Works LLC", "Finishing", "Industrial Area 4, Sharjah", "100331122300003"),
]

# key: (customer, emirate, city/area, address line, TRN, contact, phone, email, type)
CUSTOMERS = {
	"reem": ("Al Reem Developments LLC", "Abu Dhabi", "Al Reem Island", "Tower 3, Shams Boulevard, Al Reem Island", "100401234500003", "Saeed Al Mansoori", "+971 50 555 0111", "saeed.almansoori@example.com", "Company"),
	"marina": ("Marina Heights Real Estate LLC", "Dubai", "Dubai Marina", "Office 2204, Marina Plaza, Dubai Marina", "100402345600003", "Natasha Verma", "+971 55 555 0122", "natasha.verma@example.com", "Company"),
	"horizon": ("Gulf Horizon Contracting LLC", "Dubai", "Jumeirah Village Circle", "Plot 6, District 12, Jumeirah Village Circle", "100403456700003", "Imran Qureshi", "+971 52 555 0133", "imran.qureshi@example.com", "Company"),
	"logistics": ("Sharjah Logistics Park FZE", "Sharjah", "Sajaa Industrial Area", "Unit 21, Sajaa Industrial Area", "100404567800003", "Vikram Shah", "+971 56 555 0144", "vikram.shah@example.com", "Company"),
	"retail": ("Emirates Retail Holdings LLC", "Dubai", "Business Bay", "Level 9, Bay Square 7, Business Bay", "100405678900003", "Fatima Al Suwaidi", "+971 54 555 0155", "fatima.alsuwaidi@example.com", "Company"),
	"school": ("Ajman Future Schools LLC", "Ajman", "Al Jurf", "Campus Road, Al Jurf Industrial 2", "100406789000003", "Dr. Yasmin Haddad", "+971 50 555 0166", "yasmin.haddad@example.com", "Company"),
	"resort": ("Ras Al Khaimah Bay Resort and Spa LLC", "Ras Al Khaimah", "Al Marjan Island", "Al Marjan Island Boulevard", "100407890100003", "Thomas Keller", "+971 50 555 0177", "thomas.keller@example.com", "Company"),
	"clinic": ("Fujairah Medical Centre LLC", "Fujairah", "Fujairah City", "Hamad Bin Abdullah Road, Fujairah", "100408901200003", "Dr. Amal Bakr", "+971 50 555 0188", "amal.bakr@example.com", "Company"),
	"palm": ("Palm Crest Properties LLC", "Dubai", "Dubai Hills Estate", "Park Point Building, Dubai Hills Estate", "100409012300003", "Nadia Rahman", "+971 58 555 0199", "nadia.rahman@example.com", "Company"),
}

WARRANTY_TERMS = [
	# name, system, frame, glass, hardware, finish, installation, text
	("Aluworks Standard Warranty", None, 10, 5, 2, 10, 1,
	 "Frame, sealed units and finish are covered against manufacturing defects for the periods shown. Hardware wear, glass breakage and damage after handover are excluded."),
	("Shopfront Commercial Warranty", "SF50", 10, 10, 3, 10, 2,
	 "Commercial cover for shopfront framing. Accidental glass breakage, vandalism and alterations by others are excluded."),
]

SERVICE_ITEM = ("SRV-WARRANTY-VISIT", "Window and door service visit (chargeable)")

LAYOUT_EXTRA = [
	# name, category, columns, rows, frame, mullion, panel types
	("3 Panel Fixed Shopfront", "Shopfront", 3, 1, 50, 50, ["Fixed", "Fixed", "Fixed"]),
	("4 Panel Fixed Shopfront", "Shopfront", 4, 1, 50, 50, ["Fixed", "Fixed", "Fixed", "Fixed"]),
]

# QC checks: (description, type, target, tolerance, unit, mandatory)
QC_FABRICATION = [
	("Frame diagonal difference", "Measurement", 0, 2, "mm", 1),
	("Corner joints crimped and sealed", "Pass/Fail", 0, 0, "", 1),
	("Finish free of scratches and blemishes", "Pass/Fail", 0, 0, "", 1),
	("Coating thickness", "Measurement", 60, 15, "micron", 1),
	("Drain holes and weather slots cut", "Pass/Fail", 0, 0, "", 0),
]
QC_FINAL = [
	("Overall width against drawing", "Measurement", 0, 2, "mm", 1),
	("Sashes operate smoothly and lock", "Pass/Fail", 0, 0, "", 1),
	("Glass clean, no chips or scratches", "Pass/Fail", 0, 0, "", 1),
	("Gaskets and seals continuous", "Pass/Fail", 0, 0, "", 1),
	("Hardware complete and tagged to opening", "Pass/Fail", 0, 0, "", 1),
	("Protective film and labels applied", "Pass/Fail", 0, 0, "", 0),
]
QC_FINAL_DOOR = QC_FINAL + [("Door closes and latches without force", "Pass/Fail", 0, 0, "", 1)]


# ---------------------------------------------------------------------------------------------------------------------
# Projects. An opening is
#   (ref, building, floor, room, category, system key, layout, width mm, height mm, qty, glass spec, finish index,
#	installation type, direction, line discount %)
G_IGU, G_LOWE, G_T6, G_LAM, G_REF = "IGU 6T+12A+6T Clear", "IGU Low-E 6T+12Ar+6T", "Tempered Clear 6 mm", "Laminated 6.38 mm", "Reflective Blue 6 mm Tempered"
FIN_WHITE, FIN_ANTH, FIN_BLACK, FIN_BRONZE = 0, 1, 2, 3

PROJECTS = {
	"P1": {
		"boq": True, "customer": "reem", "name": "Al Reem Tower 3 - Apartment Fenestration", "location": "Al Reem Island, Abu Dhabi", "ptype": "Residential",
		"consultant": "Khatib and Alami", "contractor": "Gulf Horizon Contracting LLC", "start": "2026-01-12", "scale": 1.0,
		"until": "service", "discount": 4, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Typical floors 4-18 surveyed. Access by service lift. Blockwork reveals plastered.",
		"openings": [
			("LW-01", "Tower 3", "Typical", "Living Room", "Window", "S100", "3 Panel Sliding", 3000, 2200, 14, G_LOWE, FIN_ANTH, "Inside Reveal", "Centre Opening", 0),
			("BW-01", "Tower 3", "Typical", "Bedroom", "Window", "C60", "2 Panel Casement", 1500, 1400, 28, G_IGU, FIN_ANTH, "Inside Reveal", "Left Hand", 0),
			("BT-01", "Tower 3", "Typical", "Bathroom", "Window", "C60", "1 Panel Casement Left", 600, 900, 14, G_T6, FIN_ANTH, "Inside Reveal", "Left Hand", 2),
			("BD-01", "Tower 3", "Typical", "Balcony", "Door", "SD150", "2 Panel Sliding Door", 2400, 2400, 14, G_LOWE, FIN_ANTH, "Face Fix", "Centre Opening", 0),
		],
		"service": ("Glass", "Condensation noticed inside the sealed unit of the living room window on level 12", "Medium"),
	},
	"P2": {
		"boq": True, "customer": "marina", "name": "Marina Heights Podium and Retail Units", "location": "Dubai Marina, Dubai", "ptype": "Commercial",
		"consultant": "Atkins Gulf Design", "contractor": "Marina Heights Real Estate LLC", "start": "2026-03-02", "scale": 1.1,
		"until": "snagging", "discount": 5, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Podium level retail units. Hoarding in place, lift access restricted after 4 pm.",
		"openings": [
			("RS-01", "Podium", "Ground", "Retail Unit 1", "Shopfront", "SF50", "4 Panel Fixed Shopfront", 4800, 3000, 2, G_LAM, FIN_BLACK, "Face Fix", "Fixed", 0),
			("RS-02", "Podium", "Ground", "Retail Unit 2", "Shopfront", "SF50", "3 Panel Fixed Shopfront", 3600, 3000, 3, G_LAM, FIN_BLACK, "Face Fix", "Fixed", 0),
			("RD-01", "Podium", "Ground", "Retail Entrance", "Door", "H70", "Double Door Leaf", 1800, 2400, 5, G_T6, FIN_BLACK, "Between Walls", "Bi-Parting", 0),
			("OW-01", "Podium", "Mezzanine", "Office", "Window", "S100", "2 Panel Sliding", 2000, 1500, 8, G_IGU, FIN_BLACK, "Inside Reveal", "Centre Opening", 3),
		],
	},
	"P3": {
		"boq": True, "customer": "horizon", "name": "JVC Townhouse Community Phase 2", "location": "Jumeirah Village Circle, Dubai", "ptype": "Builder Projects",
		"consultant": "Dewan Architects", "contractor": "Gulf Horizon Contracting LLC", "start": "2026-04-06", "scale": 1.0,
		"until": "handover", "discount": 6, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Twelve townhouses, identical type A. Openings measured on three sample units and verified on the rest.",
		"openings": [
			("TW-01", "Type A", "Ground", "Majlis", "Window", "S100", "2 Panel Sliding", 2400, 1800, 12, G_IGU, FIN_WHITE, "Outside Reveal", "Centre Opening", 0),
			("TW-02", "Type A", "First", "Master Bedroom", "Window", "C60", "3 Panel Fixed and Casement", 2100, 1500, 12, G_IGU, FIN_WHITE, "Inside Reveal", "Fixed", 0),
			("TD-01", "Type A", "Ground", "Garden Door", "Door", "SD150", "2 Panel Sliding Door", 2700, 2400, 12, G_IGU, FIN_WHITE, "Face Fix", "Centre Opening", 0),
			("TD-02", "Type A", "Ground", "Main Entrance", "Door", "H70", "Single Door Leaf Right", 1000, 2200, 12, G_T6, FIN_WHITE, "Between Walls", "Right Hand", 2),
		],
	},
	"P4": {
		"boq": True, "customer": "logistics", "name": "Sharjah Logistics Park Admin Building", "location": "Sajaa Industrial Area, Sharjah", "ptype": "Industrial",
		"consultant": "Emirates Engineering Consultants", "contractor": "Sharjah Logistics Park FZE", "start": "2026-06-15", "scale": 0.9,
		"until": "install", "discount": 3, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Two-storey administration block. Scaffolding provided by client.",
		"openings": [
			("AS-01", "Admin Block", "Ground", "Reception", "Shopfront", "SF50", "3 Panel Fixed Shopfront", 4200, 3000, 2, G_REF, FIN_ANTH, "Face Fix", "Fixed", 0),
			("AW-01", "Admin Block", "First", "Offices", "Window", "S100", "2 Panel Sliding", 1800, 1400, 18, G_REF, FIN_ANTH, "Inside Reveal", "Centre Opening", 0),
			("AD-01", "Admin Block", "Ground", "Staff Entrance", "Door", "H70", "Single Door Leaf Left", 1000, 2200, 4, G_T6, FIN_ANTH, "Between Walls", "Left Hand", 0),
		],
	},
	"P5": {
		"customer": "retail", "name": "Business Bay Flagship Retail Fit-out", "location": "Business Bay, Dubai", "ptype": "Commercial",
		"consultant": "Studio Meraki Interiors", "contractor": "Emirates Retail Holdings LLC", "start": "2026-08-10", "scale": 0.8,
		"until": "fabrication", "discount": 5, "payment_terms": "30% advance, 60% on delivery, 10% on handover", "shortage": True,
		"survey_notes": "Double-height retail frontage. Night work only for external glazing.",
		"openings": [
			("FS-01", "Retail Podium", "Ground", "Main Frontage", "Shopfront", "SF50", "4 Panel Fixed Shopfront", 5200, 3400, 3, G_REF, FIN_BRONZE, "Face Fix", "Fixed", 0),
			("FS-02", "Retail Podium", "Ground", "Side Frontage", "Shopfront", "SF50", "3 Panel Fixed Shopfront", 3900, 3200, 2, G_REF, FIN_BRONZE, "Face Fix", "Fixed", 0),
			("FD-01", "Retail Podium", "Ground", "Entrance", "Door", "H70", "Double Door Leaf", 1800, 2400, 2, G_T6, FIN_BRONZE, "Between Walls", "Bi-Parting", 0),
		],
	},
	"P6": {
		"customer": "school", "name": "Ajman Future Schools Science Wing", "location": "Al Jurf, Ajman", "ptype": "Institutional",
		"consultant": "Al Habtoor Engineering Consultancy", "contractor": "Gulf Horizon Contracting LLC", "start": "2026-09-14", "scale": 1.0,
		"until": "issued", "discount": 4, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Single-storey science wing with ten laboratories. Laminated glass required in corridors.",
		"openings": [
			("LB-01", "Science Wing", "Ground", "Laboratories", "Window", "C60", "2 Panel Casement", 1800, 1500, 20, G_LAM, FIN_WHITE, "Inside Reveal", "Left Hand", 0),
			("LB-02", "Science Wing", "Ground", "Corridor", "Window", "S100", "3 Panel Sliding", 3000, 1200, 6, G_LAM, FIN_WHITE, "Inside Reveal", "Centre Opening", 0),
			("LB-03", "Science Wing", "Ground", "Lab Doors", "Door", "H70", "Single Door Leaf Right", 1000, 2200, 10, G_T6, FIN_WHITE, "Between Walls", "Right Hand", 0),
		],
	},
	"P7": {
		"customer": "resort", "name": "Al Marjan Bay Resort Villas", "location": "Al Marjan Island, Ras Al Khaimah", "ptype": "Hospitality",
		"consultant": "Hill Gulf Architects", "contractor": "Ras Al Khaimah Bay Resort and Spa LLC", "start": "2026-10-05", "scale": 1.0,
		"until": "approval", "discount": 14, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Beachfront villas. Marine-grade coating requested. Client expects a volume discount.",
		"openings": [
			("VL-01", "Villa Type B", "Ground", "Living Pavilion", "Door", "SD150", "2 Panel Sliding Door", 3600, 2600, 16, G_LOWE, FIN_BRONZE, "Face Fix", "Centre Opening", 0),
			("VL-02", "Villa Type B", "First", "Bedrooms", "Window", "S100", "2 Panel Sliding", 2400, 1800, 32, G_LOWE, FIN_BRONZE, "Inside Reveal", "Centre Opening", 0),
		],
	},
	"P8": {
		"customer": "clinic", "name": "Fujairah Medical Centre Extension", "location": "Fujairah City, Fujairah", "ptype": "Institutional",
		"consultant": "Gulf Medical Design", "contractor": "Fujairah Medical Centre LLC", "start": "2026-10-26", "scale": 1.0,
		"until": "estimate", "discount": 0, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Outpatient wing extension. Fixed glazing to corridors, openable windows to consultation rooms.",
		"openings": [
			("MC-01", "Extension", "Ground", "Consultation Rooms", "Window", "C60", "Fixed Top and Casement Bottom", 1200, 1800, 16, G_IGU, FIN_WHITE, "Inside Reveal", "Left Hand", 0),
			("MC-02", "Extension", "Ground", "Waiting Area", "Shopfront", "SF50", "3 Panel Fixed Shopfront", 4500, 3000, 2, G_LAM, FIN_WHITE, "Face Fix", "Fixed", 0),
		],
	},
	"P9": {
		"customer": "palm", "name": "Dubai Hills Villa Renovation", "location": "Dubai Hills Estate, Dubai", "ptype": "Residential",
		"consultant": "", "contractor": "", "start": "2026-11-16", "scale": 1.0, "until": "enquiry", "discount": 0,
		"payment_terms": "", "survey_notes": "",
		"openings": [],
		"enquiry_items": [("Window", "Aluminium", "S100 Sliding Window", "Replacement sliding windows to six bedrooms", 6, 14.0)],
	},
	"P10": {
		"customer": "marina", "name": "Marina Heights Sky Lounge Glazing", "location": "Dubai Marina, Dubai", "ptype": "Commercial",
		"consultant": "Atkins Gulf Design", "contractor": "Marina Heights Real Estate LLC", "start": "2026-07-06", "scale": 1.0,
		"until": "lost", "discount": 2, "payment_terms": "30% advance, 60% on delivery, 10% on handover",
		"survey_notes": "Rooftop lounge, structural glazing look requested.",
		"openings": [
			("SL-01", "Podium", "Roof", "Sky Lounge", "Shopfront", "SF50", "4 Panel Fixed Shopfront", 5400, 3200, 2, G_REF, FIN_BLACK, "Face Fix", "Fixed", 0),
		],
	},
}

# Days from the project start for each milestone (multiplied by the project's scale).
OFFSETS = {
	"enquiry": 0, "followup1": 3, "survey": 7, "config": 10, "estimate": 14, "est_approve": 15, "quote": 17, "issue": 20,
	"accept": 32, "requirement": 34, "po": 36, "receipt": 42, "production": 44, "release": 47, "issue_materials": 48,
	"fab_start": 50, "fab_step": 2, "glazing": 62, "ready": 74, "dispatch": 80, "deliver": 81, "install_job": 84,
	"install_start": 86, "install_step": 3, "snag": 100, "snag_fix": 106, "handover": 114, "service": 235,
}
