"""Warranty and service rules (framework-free).

A warranty has one end date per part. "N years from the start date" ends on the day before the Nth anniversary, so a
10 year warranty starting on 1 January 2026 covers up to and including 31 December 2035.
"""

import calendar
from datetime import date, datetime, timedelta

COMPONENTS = ("Frame", "Glass", "Hardware", "Finish", "Installation")
YEAR_FIELD = {"Frame": "frame_years", "Glass": "glass_years", "Hardware": "hardware_years", "Finish": "finish_years", "Installation": "installation_years"}
DATE_FIELD = {"Frame": "frame_until", "Glass": "glass_until", "Hardware": "hardware_until", "Finish": "finish_until", "Installation": "installation_until"}

IN_COVER, OUT_COVER = "In Warranty", "Out of Warranty"

STEPS = {
	"Open": ("Scheduled", "In Progress", "Resolved", "Cancelled"),
	"Scheduled": ("Open", "In Progress", "Resolved", "Cancelled"),
	"In Progress": ("Scheduled", "Resolved"),
	"Resolved": ("In Progress", "Closed"),
	"Closed": (),
	"Cancelled": (),
}


def as_date(value):
	if value in (None, ""):
		return None
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	return date.fromisoformat(str(value)[:10])


def add_months(start, months):
	start = as_date(start)
	total = start.month - 1 + int(months)
	year, month = start.year + total // 12, total % 12 + 1
	return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def cover_end(start, years):
	"""The last covered day, or None when there is no cover."""
	months = round(float(years or 0) * 12)
	if months <= 0:
		return None
	return add_months(start, months) - timedelta(days=1)


def cover_dates(start, terms):
	"""{component: last covered day or None} for terms holding frame_years, glass_years and so on."""
	return {c: cover_end(start, terms.get(YEAR_FIELD[c])) for c in COMPONENTS}


def last_cover(dates):
	ends = [d for d in dates.values() if d]
	return max(ends) if ends else None


def status_for(current, dates, today):
	"""Void stays void; otherwise Active while any part is covered."""
	if current == "Void":
		return "Void"
	end = last_cover(dates)
	if end is None or as_date(today) > end:
		return "Expired"
	return "Active"


def pick_terms(terms, product_system):
	"""Terms of the product system, else the terms for every system; None when there are none."""
	live = [t for t in terms if not t.get("disabled")]
	for t in live:
		if product_system and t.get("product_system") == product_system:
			return t
	for t in live:
		if not t.get("product_system"):
			return t
	return None


def verdict(status, dates, component, on_date, void_reason=None):
	"""(In Warranty | Out of Warranty, note) for a problem with one part reported on a date."""
	if status == "Void":
		return OUT_COVER, "The warranty is void" + (f": {void_reason}" if void_reason else "")
	if component not in COMPONENTS:
		return OUT_COVER, "Parts outside the warranty terms are not covered automatically. A manager can waive the charge."
	end = dates.get(component)
	if end is None:
		return OUT_COVER, f"The warranty has no cover for {component.lower()}"
	day = as_date(on_date)
	if day <= end:
		return IN_COVER, f"{component} is covered until {end.isoformat()}"
	return OUT_COVER, f"{component} cover ended on {end.isoformat()}"


def charge_problem(verdict_text, chargeable, reason):
	"""A manager may differ from the automatic decision only with a reason."""
	automatic = verdict_text == OUT_COVER
	if bool(chargeable) != automatic and not (reason or "").strip():
		return "Say why the charge differs from the warranty verdict"
	return None


def step_problem(old, new):
	if new in STEPS.get(old, ()):
		return None
	return f"A request cannot go from {old} to {new}"


def resolve_problem(visits):
	if not any((v.get("work_done") or "").strip() for v in visits):
		return "Record the work done on at least one visit before resolving"
	return None


def close_problem(chargeable, amount, invoiced):
	"""A chargeable request is closed once it is invoiced; a waived one (amount 0) can close at once."""
	if chargeable and float(amount or 0) > 0 and not invoiced:
		return "Invoice the chargeable work or set the amount to 0 before closing"
	return None


def invoice_problem(chargeable, amount, invoiced, status, item):
	if not chargeable:
		return "This request is not chargeable"
	if float(amount or 0) <= 0:
		return "Enter the amount to charge"
	if invoiced:
		return f"Already invoiced on {invoiced}"
	if status not in ("Resolved", "Closed"):
		return "Resolve the request before invoicing it"
	if not item:
		return "Choose the Item for Chargeable Service in Aluworks Settings"
	return None
