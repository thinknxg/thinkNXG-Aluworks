import frappe
from frappe import _

from thinknxg_aluworks.golive import service


def execute(filters=None):
	frappe.only_for(("System Manager", "Management User", "thinkNXG Administrator"))
	out = service.run()
	columns = [
		{"label": _("Area"), "fieldname": "group", "fieldtype": "Data", "width": 120},
		{"label": _("Check"), "fieldname": "label", "fieldtype": "Data", "width": 280},
		{"label": _("Result"), "fieldname": "level", "fieldtype": "Data", "width": 80},
		{"label": _("Detail"), "fieldname": "detail", "fieldtype": "Data", "width": 460},
	]
	s = out["summary"]
	message = _("Ready for go-live: {0}. Pass {1}, Warn {2}, Fail {3}.").format(_("yes") if s["ready"] else _("no"), s["pass"], s["warn"], s["fail"])
	return columns, out["results"], message, None, {"report_summary": [
		{"label": _("Fail"), "value": s["fail"], "indicator": "Red" if s["fail"] else "Green"},
		{"label": _("Warn"), "value": s["warn"], "indicator": "Orange" if s["warn"] else "Green"},
		{"label": _("Pass"), "value": s["pass"], "indicator": "Green"},
	]}
