"""Spreadsheet import and export of the Openings table of a site survey: framework-free parsing, validation and file building.

The columns come from the table's own field definitions (see `api/survey_sheet.py`), so nothing here names a field of the table
except the few that carry survey logic (floor, opening reference, series, unit, quantity, width, height)."""

import base64
import binascii
import csv
import io
import math
import re
import zipfile

from thinknxg_aluworks.utils.survey import opening_key, row_errors

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 2000
FORMATS = ("xlsx", "csv")
NUMERIC = ("Int", "Float")
EXPORT_TYPES = ("Data", "Select", "Int", "Float", "Link", "Small Text")
SHEET_NAME = "Openings"
_RISKY = ("=", "+", "-", "@")


class SheetError(Exception):
	"""The file cannot be read as a whole (format, size, encoding, empty)."""


def _norm(text):
	return re.sub(r"\s+", " ", str(text or "").strip()).lower()


# ---------------------------------------------------------------- columns

def export_columns(fields, exclude=()):
	"""The importable columns, in table order: [{fieldname, label, fieldtype, options, reqd, default}].

	`fields` are the child table's field definitions (dicts). Read-only, hidden and attachment fields are not importable."""
	out = []
	for f in fields:
		if f.get("fieldtype") not in EXPORT_TYPES or f.get("read_only") or f.get("hidden") or f.get("fieldname") in exclude:
			continue
		options = [o for o in str(f.get("options") or "").split("\n") if o] if f.get("fieldtype") == "Select" else str(f.get("options") or "")
		out.append({
			"fieldname": f["fieldname"], "label": f.get("label") or f["fieldname"], "fieldtype": f["fieldtype"],
			"options": options, "reqd": 1 if f.get("reqd") else 0, "default": f.get("default"),
		})
	return out


def required_columns(columns):
	"""Columns the file must contain: mandatory fields that have no default to fall back on."""
	return [c for c in columns if c["reqd"] and c["default"] in (None, "")]


# ---------------------------------------------------------------- export

def _cell(value, column):
	if value in (None, ""):
		return None
	if column["fieldtype"] == "Int":
		return int(value)
	if column["fieldtype"] == "Float":
		return float(value)
	return str(value)


def build_table(rows, columns):
	"""Header row and one list per opening row. Numbers stay numbers."""
	header = [c["label"] for c in columns]
	return [header] + [[_cell(r.get(c["fieldname"]), c) for c in columns] for r in rows]


def to_csv_bytes(table):
	"""UTF-8 with a byte order mark, so Excel opens Arabic text correctly; the reader accepts it with or without."""
	buf = io.StringIO(newline="")
	writer = csv.writer(buf, lineterminator="\r\n")
	for row in table:
		writer.writerow(["" if v is None else _csv_safe(v) for v in row])
	return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def _csv_safe(value):
	"""Text that starts with a formula character gets a leading apostrophe so a spreadsheet never runs it; the reader removes it."""
	if isinstance(value, str) and value[:1] in _RISKY:
		return "'" + value
	return value


def to_xlsx_bytes(table):
	from openpyxl import Workbook
	from openpyxl.styles import Font
	from openpyxl.utils import get_column_letter

	wb = Workbook()
	ws = wb.active
	ws.title = SHEET_NAME
	for r, row in enumerate(table, 1):
		for c, value in enumerate(row, 1):
			cell = ws.cell(row=r, column=c, value=value)
			if isinstance(value, str):
				cell.data_type = "s"  # text stays text, even when it starts with "="
			if r == 1:
				cell.font = Font(bold=True)
	for c, label in enumerate(table[0], 1):
		ws.column_dimensions[get_column_letter(c)].width = max(12, min(40, len(str(label)) + 4))
	ws.freeze_panes = "A2"
	out = io.BytesIO()
	wb.save(out)
	return out.getvalue()


def export_file(rows, columns, fmt):
	"""(file name, bytes) for the opening rows in the chosen format."""
	fmt = str(fmt or "").lower()
	if fmt not in FORMATS:
		raise SheetError(f"Unsupported file format {fmt or '(none)'}. Use xlsx or csv.")
	table = build_table(rows, columns)
	return f"NXG_Site_Survey_Openings.{fmt}", to_xlsx_bytes(table) if fmt == "xlsx" else to_csv_bytes(table)


# ---------------------------------------------------------------- read

def decode_upload(content):
	"""Bytes of an uploaded file sent as base64 (a data URL prefix is accepted)."""
	text = str(content or "")
	if "," in text[:100] and text.startswith("data:"):
		text = text.split(",", 1)[1]
	try:
		data = base64.b64decode(text, validate=False)
	except (binascii.Error, ValueError) as exc:
		raise SheetError("The file could not be read") from exc
	if len(data) > MAX_BYTES:
		raise SheetError(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MB")
	return data


def file_format(filename):
	name = str(filename or "").strip().lower()
	for fmt in FORMATS:
		if name.endswith("." + fmt):
			return fmt
	raise SheetError("Unsupported file format. Upload an .xlsx or .csv file.")


def _read_csv(data):
	try:
		text = data.decode("utf-8-sig")
	except UnicodeDecodeError as exc:
		raise SheetError("The CSV file is not UTF-8. Save it as CSV UTF-8 and upload it again.") from exc
	if "\x00" in text:
		raise SheetError("The file is not a CSV text file")
	sample = text[:4096]
	delimiter = ","
	if sample.count(";") > sample.count(",") and sample.count(";") > 0 and "\n" in sample:
		delimiter = ";"
	rows = []
	for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
		rows.append([_unquote(v) for v in row])
		if len(rows) > MAX_ROWS + 1:
			raise SheetError(f"The file has more than {MAX_ROWS} rows")
	return rows


def _unquote(value):
	return value[1:] if value[:1] == "'" and value[1:2] in _RISKY else value


def _read_xlsx(data):
	from openpyxl import load_workbook
	from openpyxl.utils.exceptions import InvalidFileException

	try:
		wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
	except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError, ValueError) as exc:
		raise SheetError("The file is not a valid .xlsx workbook") from exc
	try:
		ws = wb.worksheets[0]
		rows = []
		for row in ws.iter_rows(values_only=True):
			rows.append(list(row))
			if len(rows) > MAX_ROWS + 1:
				raise SheetError(f"The file has more than {MAX_ROWS} rows")
	finally:
		wb.close()
	return rows


def read_table(filename, data):
	"""All rows of the first worksheet (xlsx) or of the file (csv) as lists, trailing empty cells and rows removed."""
	fmt = file_format(filename)
	if fmt == "xlsx" and not data.startswith(b"PK"):
		raise SheetError("The file is not a valid .xlsx workbook")
	rows = _read_xlsx(data) if fmt == "xlsx" else _read_csv(data)
	cleaned = []
	for row in rows:
		row = list(row)
		while row and _blank(row[-1]):
			row.pop()
		cleaned.append(row)
	while cleaned and not cleaned[-1]:
		cleaned.pop()
	if not cleaned or not cleaned[0]:
		raise SheetError("The file is empty. The first row must hold the column headers.")
	return cleaned


def _blank(value):
	return value is None or (isinstance(value, str) and not value.strip())


# ---------------------------------------------------------------- map and coerce

def map_headers(header, columns):
	"""({column position: column}, file-level errors). Headers match a field label or fieldname, ignoring case and spacing."""
	by_name = {}
	for c in columns:
		by_name[_norm(c["label"])] = c
		by_name.setdefault(_norm(c["fieldname"]), c)
	mapping, errors, seen = {}, [], {}
	for pos, raw in enumerate(header):
		if _blank(raw):
			continue
		col = by_name.get(_norm(raw))
		if not col:
			errors.append(f"Column {_letters(pos)} \"{str(raw).strip()}\" is not a column of the Openings table")
			continue
		if col["fieldname"] in seen:
			errors.append(f"Column {_letters(pos)} \"{str(raw).strip()}\" repeats column {_letters(seen[col['fieldname']])}")
			continue
		seen[col["fieldname"]] = pos
		mapping[pos] = col
	present = {c["fieldname"] for c in mapping.values()}
	for c in required_columns(columns):
		if c["fieldname"] not in present:
			errors.append(f"Required column \"{c['label']}\" is missing")
	return mapping, errors


def _letters(pos):
	n, out = pos + 1, ""
	while n:
		n, rem = divmod(n - 1, 26)
		out = chr(65 + rem) + out
	return out


def coerce(value, column):
	"""(value, error) for one cell. A blank cell gives (None, None)."""
	if _blank(value):
		return None, None
	ftype = column["fieldtype"]
	if ftype in NUMERIC:
		if isinstance(value, bool):
			return None, "must be a number"
		if isinstance(value, (int, float)):
			number = float(value)
		else:
			try:
				number = float(str(value).strip())
			except ValueError:
				return None, f"\"{str(value).strip()}\" is not a number"
		if math.isnan(number) or math.isinf(number):
			return None, f"\"{value}\" is not a number"
		if ftype == "Int":
			if number != int(number):
				return None, f"\"{value}\" must be a whole number"
			return int(number), None
		return number, None
	if isinstance(value, bool):
		return None, "must be text"
	if isinstance(value, float) and value == int(value):
		value = int(value)  # a floor typed as 1 in a spreadsheet arrives as 1.0
	text = str(value).strip()
	if ftype == "Select":
		for option in column["options"]:
			if _norm(option) == _norm(text):
				return option, None
		return None, f"\"{text}\" is not one of: {', '.join(column['options'])}"
	return text, None


# ---------------------------------------------------------------- validate

def analyse(table, columns, existing, enquiry=None, mode="skip", link_checks=None, series_systems=None):
	"""Validate an uploaded table against the Openings columns and the rows already in the survey.

	`existing` are the current rows (dicts with `idx`); `mode` is "skip" (an opening already in the table is left alone) or "update"
	(the cells that are filled in the file replace the current values). `link_checks` maps a fieldname to a function that says whether a
	linked record exists; `series_systems` maps a product series to its system.

	Returns {"file_errors": [...], "rows": [...], "counts": {...}}; each row has sheet_row, status (new, update, skip, error),
	target_idx, values and errors. Nothing is changed here."""
	mapping, file_errors = map_headers(table[0], columns)
	result = {"file_errors": file_errors, "rows": [], "counts": {"new": 0, "update": 0, "skip": 0, "error": 0}}
	if file_errors:
		return result
	body = [(i, r) for i, r in enumerate(table[1:], 2) if any(not _blank(v) for v in r)]  # the header is sheet row 1
	if not body:
		result["file_errors"].append("The file has column headers but no opening rows")
		return result
	mode = "update" if mode == "update" else "skip"
	link_checks = link_checks or {}
	series_systems = series_systems or {}
	by_key = {opening_key(enquiry, r): r for r in existing if str(r.get("opening_ref") or "").strip()}
	first_seen = {}
	for sheet_row, cells in body:
		values, errors = {}, []
		for pos, col in mapping.items():
			value, problem = coerce(cells[pos] if pos < len(cells) else None, col)
			if problem:
				errors.append(f"Sheet row {sheet_row}, column \"{col['label']}\": {problem}")
			elif value is not None:
				values[col["fieldname"]] = value
		for fieldname, check in link_checks.items():
			if values.get(fieldname) and not check(values[fieldname]):
				label = next(c["label"] for c in columns if c["fieldname"] == fieldname)
				errors.append(f"Sheet row {sheet_row}, column \"{label}\": \"{values[fieldname]}\" does not exist")
		entry = {"sheet_row": sheet_row, "values": values, "errors": errors, "target_idx": None, "status": "new"}
		match = by_key.get(opening_key(enquiry, values)) if values.get("opening_ref") else None
		if match is not None:
			entry["target_idx"] = match.get("idx")
		full = dict(match, **values) if (match is not None and mode == "update") else dict(values)
		if not errors:
			full.setdefault("unit", "mm")
			full.setdefault("quantity", 1)
			probe = dict(full, opening_ref=full.get("opening_ref") or ("(generated)" if str(full.get("opening_series") or "").strip() else ""))
			errors.extend(m.replace("Row ", "Sheet row ", 1) for m in row_errors(probe, sheet_row))
			system, series = full.get("product_system"), full.get("product_series")
			if system and series and series_systems.get(series) not in (None, system):
				errors.append(f"Sheet row {sheet_row}, column \"Product Series\": {series} belongs to {series_systems[series]}, not to {system}")
		if values.get("opening_ref"):
			key = opening_key(enquiry, values)
			if key in first_seen:
				errors.append(f"Sheet row {sheet_row}: duplicates sheet row {first_seen[key]} (same building, floor, room and opening)")
			else:
				first_seen[key] = sheet_row
		if errors:
			entry["status"] = "error"
		elif match is not None:
			entry["status"] = "update" if mode == "update" else "skip"
		else:
			entry["values"] = dict(full)
		result["rows"].append(entry)
		result["counts"][entry["status"]] += 1
	if len(result["rows"]) > MAX_ROWS:
		result["file_errors"].append(f"The file has more than {MAX_ROWS} opening rows")
	return result
