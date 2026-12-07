import unittest
from xml.dom import minidom

from thinknxg_aluworks.utils import layout as L
from thinknxg_aluworks.utils.elevation import elevation_svg


def tpl(cols, rows, types, frame=50, mull=60):
	panels = [{"row_no": r, "col_no": c, "panel_type": types[(r - 1) * cols + c - 1]} for r in range(1, rows + 1) for c in range(1, cols + 1)]
	return {"columns": cols, "rows": rows, "frame_face_mm": frame, "mullion_face_mm": mull, "panels": panels}


class TestLayout(unittest.TestCase):
	def test_template_validation(self):
		self.assertEqual(L.template_errors(tpl(2, 1, ["Fixed", "Casement Left"])), [])
		bad = tpl(2, 1, ["Fixed", "Casement Left"])
		bad["panels"].pop()
		self.assertTrue(any("missing" in e for e in L.template_errors(bad)))
		dup = tpl(2, 1, ["Fixed", "Fixed"])
		dup["panels"][1].update(col_no=1)
		self.assertTrue(any("already defined" in e for e in L.template_errors(dup)))
		self.assertTrue(L.template_errors(tpl(2, 1, ["Fixed", "Wobbly"])))
		self.assertTrue(L.template_errors({**tpl(1, 1, ["Fixed"]), "columns": 9}))
		out = tpl(1, 1, ["Fixed"])
		out["panels"][0]["col_no"] = 3
		self.assertTrue(any("outside" in e for e in L.template_errors(out)))

	def test_equal_split(self):
		geo, errors = L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]))
		self.assertEqual(errors, [])
		self.assertEqual(geo["clear_w"], 1700)
		self.assertEqual(geo["col_widths"], [820.0, 820.0])
		self.assertEqual(geo["panels"][1]["x"], 50 + 820 + 60)
		self.assertEqual(len(geo["mullions"]), 1)
		self.assertEqual(geo["mullions"][0]["h"], 1100)

	def test_specified_sizes(self):
		divs = [{"axis": "Column", "index": 1, "size_mm": 500}]
		geo, errors = L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]), divs)
		self.assertEqual(geo["col_widths"], [500, 1140.0])
		both = [{"axis": "Column", "index": 1, "size_mm": 500}, {"axis": "Column", "index": 2, "size_mm": 1140}]
		self.assertEqual(L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]), both)[1], [])
		wrong = [{"axis": "Column", "index": 1, "size_mm": 500}, {"axis": "Column", "index": 2, "size_mm": 900}]
		self.assertTrue(L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]), wrong)[1])
		too_big = [{"axis": "Column", "index": 1, "size_mm": 2000}]
		self.assertTrue(L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]), too_big)[1])
		self.assertTrue(L.geometry(1800, 1200, tpl(2, 1, ["Fixed", "Fixed"]), [{"axis": "Column", "index": 5, "size_mm": 100}])[1])

	def test_grid_with_rows(self):
		geo, errors = L.geometry(1000, 2000, tpl(1, 2, ["Fixed", "Casement Left"]))
		self.assertEqual(errors, [])
		self.assertEqual(len(geo["transoms"]), 1)
		self.assertEqual(geo["row_heights"], [920.0, 920.0])
		self.assertEqual(geo["panels"][1]["y"], 50 + 920 + 60)

	def test_bad_sizes(self):
		self.assertTrue(L.geometry(0, 1000, tpl(1, 1, ["Fixed"]))[1])
		self.assertTrue(L.geometry(100, 1000, tpl(1, 1, ["Fixed"]))[1])

	def test_svg_is_well_formed(self):
		for types in (["Fixed", "Casement Left", "Sliding Right", "Tilt and Turn Right", "Top Hung", "Door Leaf Left", "Louver", "Sliding Left"],):
			geo, _ = L.geometry(2400, 1500, tpl(4, 2, types))
			svg = elevation_svg(geo, 'A "quoted" <title>')
			doc = minidom.parseString(svg)
			self.assertEqual(doc.documentElement.tagName, "svg")
			self.assertIn("&lt;title&gt;", svg)
			self.assertEqual(svg.count(">P"), 8)


if __name__ == "__main__":
	unittest.main()
