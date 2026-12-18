import base64
import io
import unittest

from thinknxg_aluworks.utils import survey_sheet as S

FIELDS = [
	{"fieldname": "building", "fieldtype": "Data", "label": "Building"},
	{"fieldname": "floor", "fieldtype": "Data", "label": "Floor", "reqd": 1},
	{"fieldname": "room", "fieldtype": "Data", "label": "Room"},
	{"fieldname": "opening_series", "fieldtype": "Data", "label": "Opening Series"},
	{"fieldname": "product_category", "fieldtype": "Select", "label": "Category", "reqd": 1, "options": "Window\nDoor\nCurtain Wall"},
	{"fieldname": "opening_ref", "fieldtype": "Data", "label": "Opening"},
	{"fieldname": "quantity", "fieldtype": "Int", "label": "Qty", "default": "1"},
	{"fieldname": "unit", "fieldtype": "Select", "label": "Unit", "options": "mm\ncm\nin", "default": "mm", "reqd": 1},
	{"fieldname": "width", "fieldtype": "Float", "label": "Width", "reqd": 1},
	{"fieldname": "height", "fieldtype": "Float", "label": "Height", "reqd": 1},
	{"fieldname": "width_mm", "fieldtype": "Float", "label": "Width (mm)", "read_only": 1},
	{"fieldname": "photo", "fieldtype": "Attach Image", "label": "Site Photograph"},
	{"fieldname": "remarks", "fieldtype": "Small Text", "label": "Remarks"},
	{"fieldname": "secret", "fieldtype": "Data", "label": "Secret", "hidden": 1},
]
COLS = S.export_columns(FIELDS)
HEAD = ["Building", "Floor", "Room", "Opening Series", "Category", "Opening", "Qty", "Unit", "Width", "Height", "Remarks"]


def run(rows, header=HEAD, **kw):
	return S.analyse([header] + rows, COLS, kw.pop("existing", []), kw.pop("enquiry", "ENQ-1"), **kw)


class TestSurveySheet(unittest.TestCase):
	def test_columns_follow_the_table_and_skip_derived_and_attachments(self):
		names = [c["fieldname"] for c in COLS]
		self.assertEqual(names[:3], ["building", "floor", "room"])
		for skipped in ("width_mm", "photo", "secret"):
			self.assertNotIn(skipped, names)
		self.assertEqual([c["fieldname"] for c in S.required_columns(COLS)], ["floor", "product_category", "width", "height"])

	def test_xlsx_round_trip_keeps_numbers_and_text(self):
		rows = [{"building": "A", "floor": "1", "room": "Hall", "opening_ref": "MW01-W-01", "product_category": "Window", "quantity": 2,
				 "unit": "mm", "width": 1200.5, "height": 1500, "remarks": "=SUM(1,1) \u0639\u0631\u0628\u064a, \"quoted\""}]
		name, data = S.export_file(rows, COLS, "xlsx")
		self.assertEqual(name, "NXG_Site_Survey_Openings.xlsx")
		table = S.read_table(name, data)
		self.assertEqual(table[0][:3], ["Building", "Floor", "Room"])
		out = S.analyse(table, COLS, [], "ENQ-1")
		self.assertEqual(out["file_errors"], [])
		v = out["rows"][0]["values"]
		self.assertEqual((v["width"], v["height"], v["quantity"]), (1200.5, 1500.0, 2))
		self.assertEqual(v["remarks"], rows[0]["remarks"])
		self.assertEqual(out["counts"]["new"], 1)

	def test_csv_round_trip_with_commas_quotes_and_utf8(self):
		rows = [{"floor": "G", "product_category": "Door", "opening_ref": "D-1", "width": 900, "height": 2100,
				 "remarks": "left, \"right\"\nnew line \u0645\u0631\u062d\u0628\u0627", "room": "-dash"}]
		name, data = S.export_file(rows, COLS, "csv")
		self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
		self.assertIn(b"'-dash", data)
		out = S.analyse(S.read_table(name, data), COLS, [], "E")
		v = out["rows"][0]["values"]
		self.assertEqual(v["remarks"], rows[0]["remarks"])
		self.assertEqual(v["room"], "-dash")
		self.assertEqual(out["rows"][0]["status"], "new")
		self.assertEqual(S.read_table("a.csv", data.replace(b"\xef\xbb\xbf", b""))[0], S.read_table("a.csv", data)[0])

	def test_defaults_blank_optionals_and_numeric_text(self):
		out = run([["", "2", "", "MW01", "window", "", "", "", "1,200", "", ""]])
		self.assertIn("column \"Width\"", " ".join(out["rows"][0]["errors"]))
		out = run([["", 2.0, "", "MW01", "window", "", "", "", "1200", 1500, ""]])
		r = out["rows"][0]
		self.assertEqual(r["status"], "new")
		self.assertEqual(r["values"]["floor"], "2")
		self.assertEqual((r["values"]["unit"], r["values"]["quantity"], r["values"]["product_category"]), ("mm", 1, "Window"))

	def test_invalid_values_name_the_row_and_column(self):
		out = run([["", "1", "", "", "Window", "W-1", "1.5", "", "abc", 1000, ""], ["", "1", "", "", "Bad", "W-2", 1, "ft", 500, 500, ""]])
		text = "\n".join(e for r in out["rows"] for e in r["errors"])
		self.assertIn("Sheet row 2, column \"Qty\": \"1.5\" must be a whole number", text)
		self.assertIn("Sheet row 2, column \"Width\": \"abc\" is not a number", text)
		self.assertIn("Sheet row 3, column \"Category\"", text)
		self.assertIn("Sheet row 3, column \"Unit\"", text)
		self.assertEqual(out["counts"]["error"], 2)

	def test_business_rules_are_reused(self):
		out = run([["", "1", "", "", "Window", "", 1, "mm", 0, 1000, ""]])
		text = " ".join(out["rows"][0]["errors"])
		self.assertIn("Sheet row 2: Enter an Opening Series", text)
		self.assertIn("Width must be greater than zero", text)
		out = run([["", "1", "", "MW01", "Window", "", 1, "mm", 1000, 1000, ""]])
		self.assertEqual(out["rows"][0]["status"], "new")  # the number is generated when the survey is saved

	def test_missing_unknown_and_repeated_columns(self):
		out = S.analyse([["Floor", "Category", "Width", "Colour", "Floor"], ["1", "Window", 1, 2, 3]], COLS, [], None)
		text = "\n".join(out["file_errors"])
		self.assertIn("Required column \"Height\" is missing", text)
		self.assertIn("\"Colour\" is not a column", text)
		self.assertIn("repeats column A", text)
		self.assertEqual(out["rows"], [])

	def test_headers_match_fieldnames_case_and_spacing(self):
		header = ["floor", " PRODUCT_CATEGORY", "Width", "height", "opening_ref"]
		out = S.analyse([header, ["1", "Door", 900, 2100, "D-1"]], COLS, [], None)
		self.assertEqual(out["file_errors"], [])
		self.assertEqual(out["counts"]["new"], 1)

	def test_duplicates_in_file_and_existing_openings(self):
		existing = [{"idx": 4, "building": "A", "floor": "1", "room": "Hall", "opening_ref": "W-1", "width": 1000, "height": 1000, "product_category": "Window", "unit": "mm"}]
		row = lambda ref, w: ["A", "1", "Hall", "", "Window", ref, 1, "mm", w, 1000, ""]
		rows = [row("W-1", 2000), row("W-2", 800), row("w-2", 900)]
		skip = run(rows, existing=existing)
		self.assertEqual([r["status"] for r in skip["rows"]], ["skip", "new", "error"])
		self.assertIn("duplicates sheet row 3", skip["rows"][2]["errors"][0])
		self.assertEqual(skip["rows"][0]["target_idx"], 4)
		upd = run(rows[:1], existing=existing, mode="update")
		self.assertEqual((upd["rows"][0]["status"], upd["rows"][0]["target_idx"]), ("update", 4))
		self.assertEqual(upd["rows"][0]["values"]["width"], 2000.0)
		blank = run([["A", "1", "Hall", "", "Window", "W-1", "", "", "", "", ""]], existing=existing, mode="update")
		self.assertEqual(blank["rows"][0]["status"], "update")  # an empty cell never wipes the current value
		self.assertNotIn("width", blank["rows"][0]["values"])

	def test_links_and_series_system(self):
		header = HEAD + ["Product System", "Product Series"]
		cols = S.export_columns(FIELDS + [{"fieldname": "product_system", "fieldtype": "Link", "label": "Product System", "options": "NXG Product System"},
										  {"fieldname": "product_series", "fieldtype": "Link", "label": "Product Series", "options": "NXG Product Series"}])
		row = ["", "1", "", "", "Window", "W-1", 1, "mm", 1000, 1000, "", "SYS-A", "SER-B"]
		out = S.analyse([header, row], cols, [], None, link_checks={"product_system": lambda v: v == "SYS-A", "product_series": lambda v: True},
						series_systems={"SER-B": "SYS-B"})
		self.assertIn("belongs to SYS-B, not to SYS-A", " ".join(out["rows"][0]["errors"]))
		out = S.analyse([header, row], cols, [], None, link_checks={"product_system": lambda v: False})
		self.assertIn("\"SYS-A\" does not exist", out["rows"][0]["errors"][0])

	def test_file_level_errors(self):
		with self.assertRaises(S.SheetError):
			S.read_table("a.xls", b"x")
		with self.assertRaises(S.SheetError):
			S.read_table("a.csv", b"")
		with self.assertRaises(S.SheetError):
			S.read_table("a.csv", "Floor\n\xe9".encode("latin-1"))
		with self.assertRaises(S.SheetError):
			S.read_table("a.xlsx", b"not a workbook")
		with self.assertRaises(S.SheetError):
			S.read_table("a.xlsx", b"PK\x03\x04junk")
		with self.assertRaises(S.SheetError):
			S.export_file([], COLS, "pdf")
		out = S.analyse([HEAD], COLS, [], None)
		self.assertIn("no opening rows", out["file_errors"][0])
		out = S.analyse([HEAD, [None] * 3, []], COLS, [], None)
		self.assertIn("no opening rows", out["file_errors"][0])

	def test_empty_workbook_and_upload_decoding(self):
		from openpyxl import Workbook
		buf = io.BytesIO()
		Workbook().save(buf)
		with self.assertRaises(S.SheetError):
			S.read_table("a.xlsx", buf.getvalue())
		raw = b"Floor,Category,Width,Height\n1,Window,1,1\n"
		encoded = "data:text/csv;base64," + base64.b64encode(raw).decode()
		self.assertEqual(S.decode_upload(encoded), raw)
		with self.assertRaises(S.SheetError):
			S.decode_upload(base64.b64encode(b"0" * (S.MAX_BYTES + 1)).decode())

	def test_first_sheet_semicolon_csv_and_formula_cells_are_text(self):
		from openpyxl import Workbook
		wb = Workbook()
		wb.active.append(["Floor", "Category", "Width", "Height", "Remarks", "Opening"])
		wb.active.append(["1", "Window", 10, 20, "=1+1", "W-1"])
		wb.create_sheet("Other").append(["x"])
		buf = io.BytesIO()
		wb.save(buf)
		out = S.analyse(S.read_table("a.xlsx", buf.getvalue()), COLS, [], None)
		self.assertEqual(out["counts"]["new"], 1)
		semi = S.read_table("a.csv", b"Floor;Category;Width;Height;Opening\n1;Door;900;2100;D-1\n")
		self.assertEqual(S.analyse(semi, COLS, [], None)["counts"]["new"], 1)
