"""Layout templates for the Gulf Extrusions systems (pure data, no frappe import).

Every template is for aluminium and is named "Gulf ...". Each lists the systems whose calculation rules cover all of its
panel types, mullions and transoms (the calculator skips an element that has no rule, so a template is only offered for
systems that can build every part of it). Row 1 is the top row. Frame and mullion faces are typical values; set your own
on the template if the Gulf Extrusions profile faces differ.
"""

SLIDING = ("Sliding 105/125", "TB 105 Sliding", "Montana TB 120 Sliding")
HINGED = ("Hinged 45", "TB 600")
DOORS = ("Hinged 45 Door", "TB 600 Door")
CURTAIN = ("Vortex 70", "Vortex 70 Kit B", "Curtain Wall 50")

F, SL, SR, CL, CR, TH, DL, DR = "Fixed", "Sliding Left", "Sliding Right", "Casement Left", "Casement Right", "Top Hung", "Door Leaf Left", "Door Leaf Right"

# name, category, columns, rows, frame face, mullion face, panel types row-major, systems
LAYOUTS = [
	("Gulf 4 Panel Sliding", "Window", 4, 1, 50, 0, [SL, SR, SL, SR], SLIDING),
	("Gulf 3 Panel Sliding with Fixed Left", "Window", 3, 1, 50, 0, [F, SL, SR], SLIDING),
	("Gulf 3 Panel Sliding with Fixed Right", "Window", 3, 1, 50, 0, [SL, SR, F], SLIDING),
	("Gulf 2 Panel Fixed Window", "Window", 2, 1, 50, 60, [F, F], SLIDING + HINGED),
	("Gulf Fixed Top and 2 Casement Bottom", "Window", 2, 2, 50, 60, [F, F, CL, CR], HINGED),
	("Gulf Casement with Fixed Side Light Left", "Window", 2, 1, 50, 60, [F, CR], HINGED),
	("Gulf Casement with Fixed Side Light Right", "Window", 2, 1, 50, 60, [CL, F], HINGED),
	("Gulf Single Door Left with Fanlight", "Door", 1, 2, 50, 60, [F, DL], DOORS),
	("Gulf Single Door Right with Fanlight", "Door", 1, 2, 50, 60, [F, DR], DOORS),
	("Gulf Double Door with Fanlight", "Door", 2, 2, 50, 60, [F, F, DL, DR], DOORS),
	("Gulf Single Door Left with Side Light", "Door", 2, 1, 50, 60, [DL, F], DOORS),
	("Gulf Single Door Right with Side Light", "Door", 2, 1, 50, 60, [F, DR], DOORS),
	("Gulf 2x2 Curtain Wall Fixed", "Curtain Wall", 2, 2, 50, 50, [F] * 4, CURTAIN),
	("Gulf 3x2 Curtain Wall Fixed", "Curtain Wall", 3, 2, 50, 50, [F] * 6, CURTAIN),
	("Gulf 3x3 Curtain Wall Fixed", "Curtain Wall", 3, 3, 50, 50, [F] * 9, CURTAIN),
	("Gulf 4x3 Curtain Wall Fixed", "Curtain Wall", 4, 3, 50, 50, [F] * 12, CURTAIN),
	("Gulf 3x3 Curtain Wall Top Hung Centre", "Curtain Wall", 3, 3, 50, 50, [F, F, F, F, TH, F, F, F, F], CURTAIN),
	("Gulf 3x2 Curtain Wall Top Hung Top Row", "Curtain Wall", 3, 2, 50, 50, [TH, TH, TH, F, F, F], CURTAIN),
	("Gulf 2x3 Curtain Wall Casement Pair", "Curtain Wall", 2, 3, 50, 50, [F, F, CL, CR, F, F], CURTAIN),
]
NAMES = [l[0] for l in LAYOUTS]


def panels(layout):
	_name, _cat, cols, rows, _f, _m, types, _systems = layout
	return [{"row_no": r, "col_no": c, "panel_type": types[(r - 1) * cols + c - 1]} for r in range(1, rows + 1) for c in range(1, cols + 1)]


def needed_elements(layout):
	"""The rule elements a layout needs: the frame, every panel type, and mullions and transoms where it has them."""
	_name, _cat, cols, rows, _f, _m, types, _systems = layout
	need = {"Frame"} | set(types)
	if cols > 1:
		need.add("Vertical Mullion")
	if rows > 1:
		need.add("Horizontal Transom")
	return need


def description(layout):
	return "Gulf Extrusions layout for: " + ", ".join(layout[7]) + "."
