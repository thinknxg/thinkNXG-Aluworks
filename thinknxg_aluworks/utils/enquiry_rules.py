"""Framework-free enquiry rules: status flow, validation, follow-up summary, reminders and conversion statistics."""

from datetime import date, datetime

STATUSES = ("Open", "Survey Pending", "Survey Done", "Estimation", "Quoted", "Negotiation", "Won", "Lost", "On Hold")
TERMINAL = ("Won", "Lost")
CLOSED_FOR_REMINDERS = ("Won", "Lost", "On Hold")
# From a terminal status only these moves are allowed (Won is final; Lost may be reopened).
REOPEN = {"Won": (), "Lost": ("Open", "On Hold")}


def _flt(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def _d(v):
	if not v:
		return None
	if isinstance(v, datetime):
		return v.date()
	if isinstance(v, date):
		return v
	return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()


def transition_allowed(old, new):
	if not old or old == new:
		return True
	if new not in STATUSES:
		return False
	if old in REOPEN:
		return new in REOPEN[old]
	return True


def enquiry_errors(v):
	errors = []
	if not (v.get("mobile_no") or v.get("email_id")):
		errors.append("Enter at least a mobile number or an email address for the customer contact")
	start, expected = _d(v.get("enquiry_date")), _d(v.get("expected_order_date"))
	if start and expected and expected < start:
		errors.append("Expected Order Date cannot be before the Enquiry Date")
	if _flt(v.get("estimated_project_value")) < 0:
		errors.append("Estimated Project Value cannot be negative")
	if v.get("status") == "Lost" and not v.get("lost_reason"):
		errors.append("Lost Reason is required when the enquiry is marked Lost")
	for i, row in enumerate(v.get("items") or [], 1):
		if _flt(row.get("approx_quantity")) < 0 or _flt(row.get("approx_area_sqm")) < 0:
			errors.append(f"Requirement line {i}: quantity and area cannot be negative")
	for i, row in enumerate(v.get("follow_ups") or [], 1):
		done, nxt = _d(row.get("follow_up_date")), _d(row.get("next_follow_up_date"))
		if done and nxt and nxt < done:
			errors.append(f"Follow-up {i}: next follow-up cannot be before the follow-up date")
	return errors


def follow_up_summary(v):
	"""Derive last_contacted_on / next_follow_up_date. Terminal enquiries have no next follow-up."""
	rows = [r for r in (v.get("follow_ups") or []) if _d(r.get("follow_up_date"))]
	out = {"last_contacted_on": v.get("last_contacted_on"), "next_follow_up_date": v.get("next_follow_up_date")}
	if rows:
		latest = max(enumerate(rows), key=lambda p: (_d(p[1].get("follow_up_date")), p[0]))[1]
		out["last_contacted_on"] = _d(latest.get("follow_up_date")).isoformat()
		if latest.get("next_follow_up_date"):
			out["next_follow_up_date"] = _d(latest.get("next_follow_up_date")).isoformat()
	if v.get("status") in TERMINAL:
		out["next_follow_up_date"] = None
	return out


def reminder_due(status, next_follow_up_date, today):
	"""True when an open enquiry has a follow-up due on or before `today`."""
	nxt, today = _d(next_follow_up_date), _d(today)
	return bool(nxt and today and nxt <= today and status not in CLOSED_FOR_REMINDERS)


GROUP_FIELDS = {
	"Month": "month",
	"Sales Representative": "sales_representative",
	"Enquiry Source": "enquiry_source",
	"Material Type": "material_type",
	"Project Type": "project_type",
}


def _group_key(row, group_by):
	if group_by == "Month":
		d = _d(row.get("enquiry_date"))
		return d.strftime("%Y-%m") if d else "Unknown"
	return row.get(GROUP_FIELDS[group_by]) or "Not Set"


def conversion_table(enquiries, group_by="Month"):
	"""Enquiry -> order conversion grouped by `group_by`.

	conversion_pct = won / total; win_rate_pct = won / (won + lost), i.e. of the decided enquiries.
	"""
	if group_by not in GROUP_FIELDS:
		raise ValueError(f"Unknown grouping: {group_by}")
	buckets = {}
	for row in enquiries:
		b = buckets.setdefault(
			_group_key(row, group_by), dict(total=0, won=0, lost=0, open=0, total_value=0.0, won_value=0.0)
		)
		b["total"] += 1
		b["total_value"] += _flt(row.get("estimated_project_value"))
		status = row.get("status")
		if status == "Won":
			b["won"] += 1
			b["won_value"] += _flt(row.get("estimated_project_value"))
		elif status == "Lost":
			b["lost"] += 1
		else:
			b["open"] += 1
	out = []
	for key in sorted(buckets):
		b = buckets[key]
		decided = b["won"] + b["lost"]
		out.append(
			{
				"group": key,
				**b,
				"conversion_pct": round(b["won"] * 100.0 / b["total"], 1) if b["total"] else 0.0,
				"win_rate_pct": round(b["won"] * 100.0 / decided, 1) if decided else 0.0,
			}
		)
	return out
