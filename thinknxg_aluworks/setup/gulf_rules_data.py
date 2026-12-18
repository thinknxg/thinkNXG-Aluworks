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
		("Frame", [], [
			_p("13009", "W", "1", "45", "Upper frame"),
			_p("13010", "W", "1", "45", "Lower frame"),
			_p("13009", "H", "2", "45", "Side frame"),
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
			_p("20519", "PH", "1", "45", "Sash stile"),
			_p("25592", "PH", "1", "90", "Interlock profile"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Sliding Right", [("overlap", 40), ("glass_deduction", 66)], [
			_p("20519", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20519", "PH", "1", "45", "Sash stile"),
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
		]),
		("Sliding Left", [("overlap", 40), ("glass_deduction", 70)], [
			_p("20503", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20503", "PH", "2", "45", "Sash vertical"),
			_glass("PW + overlap - glass_deduction", "PH - glass_deduction"),
		]),
		("Sliding Right", [("overlap", 40), ("glass_deduction", 70)], [
			_p("20503", "PW + overlap", "2", "45", "Sash horizontal"),
			_p("20503", "PH", "2", "45", "Sash vertical"),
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
		("Horizontal Transom", [], [_p("14689", "CW", "ROWS - 1", "90", "T profile (transom)")]),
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
		("Horizontal Transom", [], [_p("20208", "CW", "ROWS - 1", "90", "T profile (transom)")]),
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
		("Horizontal Transom", [], [_p("14689", "CW", "ROWS - 1", "90", "T profile (transom)")]),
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
		("Horizontal Transom", [], [_p("20208", "CW", "ROWS - 1", "90", "T profile (transom)")]),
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


def _recode(rules, mapping):
	"""The same rules with other profile codes (a second kit of the same system)."""
	out = []
	for applies_to, constants, lines in rules:
		out.append((applies_to, list(constants), [dict(line, profile_code=mapping.get(line.get("profile_code"), line.get("profile_code"))) for line in lines]))
	return out


# the catalogue's second Vortex 70 kit (3D pages 86-87): the same layout with mullion 13509, transom 13510 and sash 13511
RULES["Vortex 70 Kit B"] = _recode(RULES["Vortex 70"], {"14015": "13509", "14128": "13510", "81201": "13511"})
