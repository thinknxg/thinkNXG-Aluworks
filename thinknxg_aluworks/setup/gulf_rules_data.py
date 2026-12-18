"""Calculation rules for the Gulf Extrusions systems (pure data, no frappe import).

Profile choices come from the 3D section and assembly pages of the Gulf Extrusions catalogues. The catalogues give no
cutting formulas, so the lengths follow the usual window rules and every deduction is an editable constant:

  - overlap		  how far a sliding sash runs into the next one
  - glass_bite	   curtain wall glass: how far the glass edge runs behind the profile (glass_clearance: gap left all round)
  - leaf_gap		 clearance between a door leaf and its frame opening (glass_deduction_w and _h: profile faces taken off the leaf)
  - sash_gap		 total clearance between a casement sash and its frame opening
  - bead_allowance   how much longer a glazing bead is cut than the glass edge it holds
  - glass_deduction  profile faces and rebate taken off the sash or panel size to get the glass size

Check the constants against Gulf Extrusions' fabrication data before you produce cutting lists.
"""

from thinknxg_aluworks.setup.gulf_accessories_data import ITEM_PREFIX

CHECK_NOTE = "Profiles from the Gulf Extrusions catalogue 3D section pages. Lengths follow the usual window rules and the constants overlap and glass_deduction are typical values: confirm them with Gulf Extrusions fabrication data before cutting."


def _p(code, length, qty, angle, text):
	return {"component_kind": "Profile", "profile_code": code, "length_formula": length, "qty_formula": qty, "cut_angle": angle, "description": text}


def _glass(width, height):
	return {"component_kind": "Glass", "width_formula": width, "height_formula": height, "qty_formula": "1"}


def _sash(lines, constants):
	return lines, constants


# system key -> list of (applies_to, constants, lines)
RULES = {
	"Sliding 105/125": [
		("Frame", [("fly_screen", 0)], [
			_p("13009", "W", "1", "45", "Upper frame"),
			_p("13010", "W", "1", "45", "Lower frame"),
			_p("13009", "H", "2", "45", "Side frame"),
			_p("10657", "W", "1", "90", "Dust proof profile"),
		]),
		("Vertical Mullion", [], [_p("13012", "CH", "COLS - 1", "90", "Interlock profile")]),
		("Sliding Left", [("overlap", 40), ("glass_deduction", 62)], [
			_p("11279", "PW + overlap", "1", "90", "Upper sash"),
			_p("13013", "PW + overlap", "1", "90", "Lower sash"),
			_p("13011", "PH", "1", "90", "Lateral sash"),
			_p("11279", "PH", "1", "90", "Interlock stile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Sliding Right", [("overlap", 40), ("glass_deduction", 62)], [
			_p("11279", "PW + overlap", "1", "90", "Upper sash"),
			_p("13013", "PW + overlap", "1", "90", "Lower sash"),
			_p("13011", "PH", "1", "90", "Lateral sash"),
			_p("11279", "PH", "1", "90", "Interlock stile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("10464", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"TB 105 Sliding": [
		("Frame", [], [
			_p("20517", "W", "2", "45", "Frame horizontal"),
			_p("20517", "H", "2", "45", "Frame vertical"),
		]),
		("Vertical Mullion", [], [_p("25592", "CH", "COLS - 1", "90", "Interlock profile")]),
		("Sliding Left", [("overlap", 40), ("glass_deduction", 66)], [
			_p("20519", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20519", "PH", "2", "45", "Sash vertical"),
			_p("25592", "PH", "1", "90", "Interlock profile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Sliding Right", [("overlap", 40), ("glass_deduction", 66)], [
			_p("20519", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20519", "PH", "2", "45", "Sash vertical"),
			_p("25592", "PH", "1", "90", "Interlock profile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("20520", "PW", "2", "45", "Fix adaptor horizontal"),
			_p("20520", "PH", "2", "45", "Fix adaptor vertical"),
			_p("10464", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"Montana TB 120 Sliding": [
		("Frame", [], [
			_p("20501", "W", "2", "45", "Frame horizontal"),
			_p("20501", "H", "2", "45", "Frame vertical"),
			_p("22193", "W", "1", "90", "Upper cover clip"),
			_p("22193", "H", "2", "90", "Side cover clip"),
			_p("22159", "W", "1", "90", "Lower clipping rail"),
			_p("22414", "W", "1", "90", "Dust proof profile"),
		]),
		("Sliding Left", [("overlap", 40), ("glass_deduction", 70)], [
			_p("20503", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20503", "PH", "2", "45", "Sash vertical"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Sliding Right", [("overlap", 40), ("glass_deduction", 70)], [
			_p("20503", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20503", "PH", "2", "45", "Sash vertical"),
			_p("22153", "PH", "1", "90", "Interlock profile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		# fixed top / side lights (assembly details B2-B5): the light is held between a glass stop on each face
		("Fixed", [("glass_deduction", 40)], [
			_p("22154", "PW", "4", "45", "Glass stop, top and bottom (inside and outside)"),
			_p("22154", "PH", "4", "45", "Glass stop, sides (inside and outside)"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		# detail B4: mullion between two fixed lights
		("Vertical Mullion", [], [_p("20505", "CH", "COLS - 1", "90", "Mullion")]),
	],
	"Hinged 45": [
		("Frame", [], [
			_p("12984", "W", "2", "45", "Frame horizontal"),
			_p("12984", "H", "2", "45", "Frame vertical"),
		]),
		("Vertical Mullion", [], [_p("14689", "CH", "COLS - 1", "90", "T profile (mullion)")]),
		("Horizontal Transom", [], [_p("14689", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "T profile (transom)")]),
		("Casement Left", [("sash_gap", 14), ("glass_deduction", 100), ("bead_allowance", 10)], [
			_p("12986", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("12986", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_p("10464", "PW - glass_deduction + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH - glass_deduction + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Casement Right", [("sash_gap", 14), ("glass_deduction", 100), ("bead_allowance", 10)], [
			_p("12986", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("12986", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_p("10464", "PW - glass_deduction + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH - glass_deduction + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("10464", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"TB 600": [
		("Frame", [], [
			_p("20206", "W", "2", "45", "Frame horizontal"),
			_p("20206", "H", "2", "45", "Frame vertical"),
		]),
		("Vertical Mullion", [], [_p("20208", "CH", "COLS - 1", "90", "T profile (mullion)")]),
		("Horizontal Transom", [], [_p("20208", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "T profile (transom)")]),
		("Casement Left", [("sash_gap", 14), ("glass_deduction", 100), ("bead_allowance", 10)], [
			_p("20207", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("20207", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_p("10372", "PW - glass_deduction + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH - glass_deduction + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Casement Right", [("sash_gap", 14), ("glass_deduction", 100), ("bead_allowance", 10)], [
			_p("20207", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("20207", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_p("10372", "PW - glass_deduction + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH - glass_deduction + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("10372", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"Hinged 45 Door": [
		("Frame", [], [
			_p("12985", "W", "1", "45", "Frame top"),
			_p("12985", "H", "2", "45", "Frame side"),
			_p("10692", "W", "1", "90", "Frame adaptor top"),
			_p("10692", "H", "2", "90", "Frame adaptor side"),
			_p("10077", "W", "1", "90", "Threshold"),
		]),
		("Vertical Mullion", [], [_p("14689", "CH", "COLS - 1", "90", "T profile (mullion)")]),
		("Horizontal Transom", [], [_p("14689", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "T profile (transom)")]),
		("Door Leaf Left", [("leaf_gap", 10), ("glass_deduction_w", 130), ("glass_deduction_h", 300), ("bead_allowance", 10)], [
			_p("13126", "PH - leaf_gap", "2", "45", "Leaf stile"),
			_p("13126", "PW - leaf_gap", "1", "45", "Leaf top rail"),
			_p("13006", "PW - leaf_gap", "1", "45", "Leaf bottom profile"),
			_p("10464", "PW - glass_deduction_w + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH - glass_deduction_h + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction_w", "PH - glass_deduction_h"),
		]),
		("Door Leaf Right", [("leaf_gap", 10), ("glass_deduction_w", 130), ("glass_deduction_h", 300), ("bead_allowance", 10)], [
			_p("13126", "PH - leaf_gap", "2", "45", "Leaf stile"),
			_p("13126", "PW - leaf_gap", "1", "45", "Leaf top rail"),
			_p("13006", "PW - leaf_gap", "1", "45", "Leaf bottom profile"),
			_p("10464", "PW - glass_deduction_w + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH - glass_deduction_h + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction_w", "PH - glass_deduction_h"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("10464", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10464", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"TB 600 Door": [
		("Frame", [], [
			_p("20211", "W", "1", "45", "Frame top"),
			_p("20211", "H", "2", "45", "Frame side"),
			_p("09006", "W", "1", "90", "Threshold"),
		]),
		("Vertical Mullion", [], [_p("20208", "CH", "COLS - 1", "90", "T profile (mullion)")]),
		("Horizontal Transom", [], [_p("20208", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "T profile (transom)")]),
		("Door Leaf Left", [("leaf_gap", 10), ("glass_deduction_w", 130), ("glass_deduction_h", 300), ("bead_allowance", 10)], [
			_p("20213", "PH - leaf_gap", "2", "45", "Leaf stile"),
			_p("20213", "PW - leaf_gap", "1", "45", "Leaf top rail"),
			_p("20227", "PW - leaf_gap", "1", "45", "Leaf bottom profile"),
			_p("10372", "PW - glass_deduction_w + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH - glass_deduction_h + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction_w", "PH - glass_deduction_h"),
		]),
		("Door Leaf Right", [("leaf_gap", 10), ("glass_deduction_w", 130), ("glass_deduction_h", 300), ("bead_allowance", 10)], [
			_p("20213", "PH - leaf_gap", "2", "45", "Leaf stile"),
			_p("20213", "PW - leaf_gap", "1", "45", "Leaf top rail"),
			_p("20227", "PW - leaf_gap", "1", "45", "Leaf bottom profile"),
			_p("10372", "PW - glass_deduction_w + bead_allowance", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH - glass_deduction_h + bead_allowance", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction_w", "PH - glass_deduction_h"),
		]),
		("Fixed", [("glass_deduction", 40)], [
			_p("10372", "PW", "2", "45", "Glazing bead horizontal"),
			_p("10372", "PH", "2", "45", "Glazing bead vertical"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"Vortex 70": [
		("Frame", [], [
			_p("14015", "H", "2", "90", "Edge mullion"),
			_p("14128", "(CW - (COLS - 1) * MULLION) / COLS", "2 * COLS", "90", "Edge transom"),
		]),
		("Vertical Mullion", [], [_p("14015", "H", "COLS - 1", "90", "Mullion")]),
		("Horizontal Transom", [], [_p("14128", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "Transom")]),
		("Fixed", [("glass_bite", 15), ("glass_clearance", 5)], [_glass("PW + 2 * glass_bite - 2 * glass_clearance", "PH + 2 * glass_bite - 2 * glass_clearance")]),
		("Casement Left", [("sash_gap", 14), ("glass_deduction", 100)], [
			_p("81201", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("81201", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Casement Right", [("sash_gap", 14), ("glass_deduction", 100)], [
			_p("81201", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("81201", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Top Hung", [("sash_gap", 14), ("glass_deduction", 100)], [
			_p("81201", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("81201", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
	"Curtain Wall 50": [
		("Frame", [], [
			_p("13794", "H", "2", "90", "Edge mullion"),
			_p("11388", "H", "2", "90", "Edge pressure plate"),
			_p("11069", "H", "2", "90", "Edge cover cap"),
			_p("13794", "(CW - (COLS - 1) * MULLION) / COLS", "2 * COLS", "90", "Edge transom"),
			_p("11472", "(CW - (COLS - 1) * MULLION) / COLS", "2 * COLS", "90", "Edge transom pressure plate adaptor"),
			_p("11388", "(CW - (COLS - 1) * MULLION) / COLS", "2 * COLS", "90", "Edge transom pressure plate"),
			_p("11069", "(CW - (COLS - 1) * MULLION) / COLS", "2 * COLS", "90", "Edge transom cover cap"),
		]),
		("Vertical Mullion", [], [
			_p("13794", "H", "COLS - 1", "90", "Mullion"),
			_p("11388", "H", "COLS - 1", "90", "Pressure plate"),
			_p("11069", "H", "COLS - 1", "90", "Cover cap"),
		]),
		("Horizontal Transom", [], [
			_p("13794", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "Transom"),
			_p("11472", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "Pressure plate adaptor"),
			_p("11388", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "Transom pressure plate"),
			_p("11069", "(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS", "90", "Transom cover cap"),
		]),
		("Fixed", [("glass_bite", 15), ("glass_clearance", 5)], [_glass("PW + 2 * glass_bite - 2 * glass_clearance", "PH + 2 * glass_bite - 2 * glass_clearance")]),
		("Casement Left", [("sash_gap", 40), ("glass_deduction", 130)], [
			_p("10744", "PH", "2", "45", "Vent frame vertical"),
			_p("10744", "PW", "2", "45", "Vent frame horizontal"),
			_p("13212", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("13212", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Casement Right", [("sash_gap", 40), ("glass_deduction", 130)], [
			_p("10744", "PH", "2", "45", "Vent frame vertical"),
			_p("10744", "PW", "2", "45", "Vent frame horizontal"),
			_p("13212", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("13212", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
		("Top Hung", [("sash_gap", 40), ("glass_deduction", 130)], [
			_p("10744", "PH", "2", "45", "Vent frame vertical"),
			_p("10744", "PW", "2", "45", "Vent frame horizontal"),
			_p("13212", "PH - sash_gap", "2", "45", "Sash vertical"),
			_p("13212", "PW - sash_gap", "2", "45", "Sash horizontal"),
			_glass("PW - glass_deduction", "PH - glass_deduction"),
		]),
	],
}


def _a(ref, qty, text, condition=None):
	line = {"component_kind": "Accessory", "item": ITEM_PREFIX + ref, "qty_formula": qty, "description": text}
	if condition:
		line["condition"] = condition
	return line


def _perim(glass, times=1):
	"""Metres of edge around a glass line, from that line's own width and height formulas."""
	expr = f"(2 * ({glass['width_formula']}) + 2 * ({glass['height_formula']})) / 1000"
	return expr if times == 1 else f"{times} * {expr}"


_SASH_M = "(2 * PW + 2 * PH) / 1000"  # round the opening of a casement sash
_SASH_OUT_M = "(2 * (PW - sash_gap) + 2 * (PH - sash_gap)) / 1000"  # round the outside of the sash itself

# gaskets, cleats, brushes, fixings and operating hardware per (system, panel type); each builder gets the rule's glass line
# (a catalogue reference with the same code is in gulf_accessories_data)
_FRAME_M = "(2 * W + 2 * H) / 1000"  # round the whole frame
_PIECE = "((CW - (COLS - 1) * MULLION) / COLS)"  # one transom piece between two mullions
_EDGE_TRANSOM_M = "(CW - (COLS - 1) * MULLION)"  # the top and bottom edge transoms, per run of the width
_DRAIN = lambda ref_valve, ref_deflector: [_a(ref_valve, "2", "Drainage valve"), _a(ref_deflector, "2", "Deflector")]
_GLAZING_45 = lambda g: [_a("GE-G-002", _perim(g), "Front glazing gasket"), _a("GE-G-011", _perim(g), "Glazing bead gasket")]
_MONTANA_SASH = lambda g: [
	_a("THERMAL-STRIP-16MM", "2 * (2 * (PW + overlap) + 2 * PH) / 1000", "Thermal strips, 2 per sash profile"),
	_a("CA-20503", "4", "Sash corner cleat"),
	_a("EPDM-20503-3", _perim(g), "Sealing rubber, outward side"),
	_a("EPDM-20503-4", _perim(g), "Sealing rubber, inward side"),
	_a("GUXSDR0100", "2", "Double adjustable roller"),
	_a("HOS-503", "2", "Roller holding strip"),
	_a("SCR-20", "4", "Roller fixing screw"),
	_a("SCR-32", "8", "Sash corner screw"),
	_a("BRUSH-10MM", "2 * PH / 1000", "Fin brush on the sash"),
	_a("GUXPCM0100", "1", "Operating handle"),
	_a("GUXBSM0100", "1", "Manual lock"),
]
_TB105_SASH = lambda g: [
	_a("CA-20519", "4", "Sash corner cleat"),
	_a("EPDM-20519", _perim(g), "Sealing U-type rubber"),
	_a("EPDM-INTERLOCK-20519", "PH / 1000", "Interlock rubber"),
	_a("SCR-45", "8", "Sash corner screw"),
	_a("SCR-19", "4", "Interlock fixing screw"),
	_a("BRUSH-3MM", "2 * PH / 1000", "Sash brush"),
	_a("ROLLER-20517-1", "2", "Two wheel adjustable carriage"),
	_a("HANDLE-20519", "1", "Inside handle set"),
	_a("THERMAL-STRIP-TB105", "2 * (2 * (PW + overlap) + 2 * PH) / 1000", "Thermal strips, 2 per sash profile"),
]
_SLIDING_105_SASH = lambda g: [
	_a("GE-G-010", _perim(g, 2), "Glazing bead gasket, both faces"),
	_a("SCR-45", "8", "Sash corner screw"),
	_a("BRUSH-3MM", "2 * PH / 1000", "Sash brush"),
	_a("NED-105", "2", "Needle bearing roller"),
	_a("HOS-503", "2", "Roller holding strip"),
	_a("SCR-20", "4", "Roller fixing screw"),
	_a("FLUSH-HANDLE", "1", "Flush handle"),
]
_FIXED_RUBBERS = lambda g: [
	_a("EPDM-20503-3", _perim(g), "Sealing rubber, outward side"),
	_a("600.13.007", _perim(g), "Sealing rubber, inward side"),
]
_TB600_GLASS = lambda g: [
	_a("600.13.001", _perim(g), "Front glazing rubber"),
	_a("600.13.003", _perim(g), "Glazing bead rubber"),
]
_TB600_CASEMENT = lambda g: _TB600_GLASS(g) + [
	_a("600.13.005", _SASH_M, "Central gasket on the frame"),
	_a("600.13.004", _SASH_M, "Contact gasket"),
	_a("600.13.008", _SASH_OUT_M, "Sash rubber"),
	_a("THERMAL-STRIP-16MM", "2 * (2 * (PW - sash_gap) + 2 * (PH - sash_gap)) / 1000", "Thermal strips, 2 per sash profile"),
	_a("600.16.040", "1", "Side hung hardware set"),
	_a("600.16.020", "1", "Handle no. 26"),
]
_HINGED_CASEMENT = lambda g: _GLAZING_45(g) + [
	_a("GE-G-013", _SASH_OUT_M, "Outer contact gasket"),
	_a("GE-G-018", _SASH_M, "Central gasket on the frame"),
	_a("HI-45", "2 if PH <= 1500 else 3", "Hinge"),
	_a("HA-45", "1", "Handle"),
] + _DRAIN("SUC-45", "SUP-45")
_HINGED_DOOR_LEAF = lambda g: _GLAZING_45(g) + [
	_a("HI-45", "3", "Hinge"),
	_a("HA-45", "1", "Handle"),
	_a("GE-G-025", "2 * (PW - leaf_gap) / 1000", "Bottom door gasket, both sides"),
	_a("GE-G-013", "(2 * (PH - leaf_gap) + (PW - leaf_gap)) / 1000", "Outer contact gasket, sides and top"),
	_a("GE-G-018", "(2 * PH + (PW - leaf_gap)) / 1000", "Central gasket on the frame, sides and top"),
	_a("GE-G-012", "(2 * (PH - leaf_gap) + (PW - leaf_gap)) / 1000", "Inner gasket on the leaf, sides and top"),
	_a("BRUSH-4MM", "(PW - leaf_gap) / 1000", "Swing door brush, bottom of the leaf"),
]
_TB600_DOOR_LEAF = lambda g: _TB600_GLASS(g) + [
	_a("600.16.026", "3", "Hinge"),
	_a("600.16.021", "1", "Handle no. 26 with lock"),
	_a("600.13.006", "(PW - leaf_gap) / 1000", "Bottom door rubber"),
	_a("BRUSH-4MM", "(PW - leaf_gap) / 1000", "Swing door brush, bottom of the leaf"),
]
_VORTEX_VENT = lambda g: [_a("CW70-RUB-4", "2 * (2 * (PW - sash_gap) + 2 * (PH - sash_gap)) / 1000", "Thermal strips, 2 per sash profile")] + _VENT_HARDWARE(g)
_VENT_HARDWARE = lambda g: [
	_a("GE-STAY-ARM", "2", "Friction stay arm"),
	_a("GE-LOCKING-SYSTEM", "1", "Locking system"),
]
ACCESSORY_LINES = {
	"Sliding 105/125": {
		"Frame": lambda g: _DRAIN("SUC-120", "SUP-120") + [_a("BRUSH-8MM", "W / 1000", "Dust proof profile brush"), _a("SCR-60", "ceil(W / 600)", "Top frame fixing screw, every 600 mm"),
			_a("BRUSH-10MM", "2 * H / 1000", "Fly screen fin brush, both vertical edges (set fly_screen to 1 when a fly screen is fitted)", "fly_screen == 1")],
		"Sliding Left": _SLIDING_105_SASH, "Sliding Right": _SLIDING_105_SASH,
		"Fixed": _GLAZING_45,
		"Vertical Mullion": lambda g: [_a("BEC-13012", "COLS - 1", "Interlock bottom end cap"), _a("TEC-13012", "COLS - 1", "Interlock top end cap"), _a("SCR-19", "4 * (COLS - 1)", "Interlock fixing screw")],
	},
	"TB 105 Sliding": {
		"Frame": lambda g: [_a("CA-20517", "4", "Frame corner cleat"), _a("EPDM-20517", _FRAME_M, "Frame rubber gasket"),
							_a("THERMAL-STRIP-TB105", "2 * (2 * W + 2 * H) / 1000", "Thermal strips, 2 per frame profile")],
		"Sliding Left": _TB105_SASH,
		"Sliding Right": lambda g: _TB105_SASH(g) + [_a("ENDCAP-25592", "2", "Interlock end caps, top and bottom")],
		"Fixed": _FIXED_RUBBERS,
	},
	"Montana TB 120 Sliding": {
		"Frame": lambda g: [
			_a("CA-20501", "4", "Frame corner cleat"), _a("EPDM-20501-1", _FRAME_M, "Frame filler rubber"),
			_a("THERMAL-STRIP-16MM", "2 * (2 * W + 2 * H) / 1000", "Thermal strips, 2 per frame profile"),
			_a("BRUSH-8MM", "W / 1000", "Dust proof profile brush"), _a("SCR-60", "ceil(W / 600)", "Top frame fixing screw, every 600 mm"),
		] + _DRAIN("SUC-120", "SUP-120"),
		"Sliding Left": _MONTANA_SASH,
		"Sliding Right": lambda g: _MONTANA_SASH(g) + [
			_a("EPDM-20503-1", "PH / 1000", "Interlock rubber"), _a("BRUSH-8MM", "PH / 1000", "Interlock brush"),
			_a("BEC-22153", "2", "Interlock end caps, top and bottom"), _a("SCR-19", "4", "Interlock fixing screw"),
		],
		"Fixed": _FIXED_RUBBERS,
	},
	"Hinged 45": {"Casement Left": _HINGED_CASEMENT, "Casement Right": _HINGED_CASEMENT, "Fixed": _GLAZING_45},
	"TB 600": {
		"Frame": lambda g: [_a("THERMAL-STRIP-16MM", "2 * (2 * W + 2 * H) / 1000", "Thermal strips, 2 per frame profile")],
		"Casement Left": _TB600_CASEMENT, "Casement Right": _TB600_CASEMENT, "Fixed": _TB600_GLASS,
	},
	"Hinged 45 Door": {
		"Frame": lambda g: [_a("SCR-60", "ceil(W / 600)", "Bottom frame fixing screw, every 600 mm"), _a("SCR-32", "ceil(W / 600)", "Threshold screw, every 600 mm")],
		"Door Leaf Left": _HINGED_DOOR_LEAF, "Door Leaf Right": _HINGED_DOOR_LEAF, "Fixed": _GLAZING_45,
	},
	"TB 600 Door": {"Door Leaf Left": _TB600_DOOR_LEAF, "Door Leaf Right": _TB600_DOOR_LEAF, "Fixed": _TB600_GLASS},
	"Vortex 70": {
		"Frame": lambda g: [_a("CW70-RUB-3", f"(2 * H + 2 * {_EDGE_TRANSOM_M}) / 1000", "Edge gasket"),
							_a("GE-I-01", "2 * 2 * H / 1000", "Thermal strips, 2 per edge mullion"), _a("GE-I-02", f"2 * 2 * {_EDGE_TRANSOM_M} / 1000", "Thermal strips, 2 per edge transom")],
		"Vertical Mullion": lambda g: [_a("CW70-RUB-3", "2 * H * (COLS - 1) / 1000", "Mullion gasket, both edges"), _a("CW70-RUB-2", "H * (COLS - 1) / 1000", "Central gasket"), _a("GE-I-01", "2 * H * (COLS - 1) / 1000", "Thermal strips, 2 per mullion")],
		"Horizontal Transom": lambda g: [_a("CW70-RUB-3", f"2 * {_PIECE} * (ROWS - 1) * COLS / 1000", "Transom gasket, both edges"), _a("CW70-RUB-2", f"{_PIECE} * (ROWS - 1) * COLS / 1000", "Central gasket"), _a("GE-I-02", f"2 * {_PIECE} * (ROWS - 1) * COLS / 1000", "Thermal strips, 2 per transom")],
		"Casement Left": _VORTEX_VENT, "Casement Right": _VORTEX_VENT, "Top Hung": _VORTEX_VENT,
	},
	"Curtain Wall 50": {
		"Frame": lambda g: [_a("GE-G-055", f"(2 * H + 2 * {_EDGE_TRANSOM_M}) / 1000", "Edge gasket on the structure"), _a("GE-G-033", f"(2 * H + 2 * {_EDGE_TRANSOM_M}) / 1000", "Edge gasket on the pressure plate")],
		"Vertical Mullion": lambda g: [_a("GE-G-055", "H * (COLS - 1) / 1000", "Mullion gasket on the structure"), _a("GE-G-033", "H * (COLS - 1) / 1000", "Mullion gasket on the pressure plate")],
		"Horizontal Transom": lambda g: [_a("GE-G-055", f"{_PIECE} * (ROWS - 1) * COLS / 1000", "Transom gasket on the structure"), _a("GE-G-033", f"{_PIECE} * (ROWS - 1) * COLS / 1000", "Transom gasket on the pressure plate")],
		**{a: (lambda g: [_a("GE-G-034", "(2 * (PW - sash_gap) + 2 * (PH - sash_gap)) / 1000", "Sash rubber")] + _VENT_HARDWARE(g)) for a in ("Casement Left", "Casement Right", "Top Hung")},
	},
}


def _add_accessories():
	for key, per_panel in ACCESSORY_LINES.items():
		for applies_to, _constants, lines in RULES[key]:
			builder = per_panel.get(applies_to)
			if builder:
				glass = next((l for l in lines if l["component_kind"] == "Glass"), None)
				lines.extend(builder(glass))


_add_accessories()


def _recode(rules, mapping):
	"""The same rules with other profile codes (a second kit of the same system)."""
	out = []
	for applies_to, constants, lines in rules:
		out.append((applies_to, list(constants), [dict(line, profile_code=mapping.get(line.get("profile_code"), line.get("profile_code"))) for line in lines]))
	return out


# Corrections to rules made by an earlier version. correct_rules() in gulf_rules.py applies one to a line only when the
# line still has exactly the old values (a line you have edited is left alone). Each entry: system key, panel type, the
# line as an earlier version generated it (match) and the values to set.
_PIECE_F = "(CW - (COLS - 1) * MULLION) / COLS"
CORRECTIONS = [
	{"system": key, "applies_to": "Horizontal Transom", "match": {"profile_code": code, "length_formula": "CW", "qty_formula": "ROWS - 1"},
	 "set": {"length_formula": _PIECE_F, "qty_formula": "(ROWS - 1) * COLS"}}
	for key, code in (("Hinged 45", "14689"), ("Hinged 45 Door", "14689"), ("TB 600", "20208"), ("TB 600 Door", "20208"))
] + [
	{"system": "TB 105 Sliding", "applies_to": side, "match": {"profile_code": "20519", "length_formula": "PH", "qty_formula": "1", "description": "Sash stile"},
	 "set": {"qty_formula": "2", "description": "Sash vertical"}}
	for side in ("Sliding Left", "Sliding Right")
] + [
	{"system": "Hinged 45", "applies_to": side, "match": {"item": ITEM_PREFIX + "GE-G-013", "qty_formula": "(2 * PW + 2 * PH) / 1000"},
	 "set": {"qty_formula": _SASH_OUT_M}} for side in ("Casement Left", "Casement Right")
] + [
	{"system": "TB 600", "applies_to": side, "match": {"item": ITEM_PREFIX + "600.13.008", "qty_formula": "(2 * PW + 2 * PH) / 1000"},
	 "set": {"qty_formula": _SASH_OUT_M}} for side in ("Casement Left", "Casement Right")
] + [
	{"system": "Hinged 45 Door", "applies_to": side, "match": {"item": ITEM_PREFIX + ref, "qty_formula": "(2 * PH + (PW - leaf_gap)) / 1000"},
	 "set": {"qty_formula": "(2 * (PH - leaf_gap) + (PW - leaf_gap)) / 1000"}}
	for side in ("Door Leaf Left", "Door Leaf Right") for ref in ("GE-G-013", "GE-G-012")
]


# the catalogue's second Vortex 70 kit (3D pages 86-87): the same layout with mullion 13509, transom 13510 and sash 13511
RULES["Vortex 70 Kit B"] = _recode(RULES["Vortex 70"], {"14015": "13509", "14128": "13510", "81201": "13511"})
