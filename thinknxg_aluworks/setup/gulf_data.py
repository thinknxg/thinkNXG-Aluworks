"""Pure helpers for the Gulf Extrusions profile library (no frappe import, so they can be unit tested)."""

import csv
import os

CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "gulf_extrusions_profiles.csv")
BRAND = "Gulf Extrusions"
STANDARD_LENGTH_MM = 6000  # the catalogues do not state the bar length; 6 m is the usual extrusion bar
ROLES = ("Frame", "Sash", "Mullion", "Transom", "Interlock", "Track", "Bead", "Gasket", "Cover Profile", "Adapter",
		 "Reinforcement", "Stile", "Rail", "Moulding", "Other")


def read_rows(path=None):
	with open(path or CSV_PATH, newline="", encoding="utf-8") as fh:
		return list(csv.DictReader(fh))


def description(row):
	text = "Gulf Extrusions " + row["profile_code"] + " - " + row["systems"]
	if row.get("child_profiles"):
		text += " (thermal break: " + row["child_profiles"] + ")"
	if str(row.get("needs_review")) == "1":
		text += " [check role]"
	return text[:140]
