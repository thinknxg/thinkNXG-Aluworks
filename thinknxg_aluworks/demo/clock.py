"""A simulated clock so the demo's documents carry realistic past dates.

While the clock runs, the date and time helpers of frappe.utils (now_datetime, now, nowdate, today, nowtime) return the
instant the loader sets. Modules that imported those helpers by name are patched too, and everything is restored on exit,
even after an error. Nothing outside the `with` block is affected.
"""

import datetime as _dt
import sys
from contextlib import contextmanager

import frappe
from frappe.utils import data as _data

_state = {"now": None}
_NAMES = ("now_datetime", "now", "nowdate", "today", "nowtime")


def _fake(name):
	def now_datetime():
		return _state["now"]

	def now():
		return _state["now"].strftime("%Y-%m-%d %H:%M:%S.%f")

	def nowdate():
		return _state["now"].strftime("%Y-%m-%d")

	def nowtime():
		return _state["now"].strftime("%H:%M:%S.%f")

	return {"now_datetime": now_datetime, "now": now, "nowdate": nowdate, "today": nowdate, "nowtime": nowtime}[name]


@contextmanager
def simulated_clock(start):
	originals = {n: getattr(_data, n) for n in _NAMES}
	fakes = {n: _fake(n) for n in _NAMES}
	swaps = []
	set_time(start)
	for mod in list(sys.modules.values()):
		d = getattr(mod, "__dict__", None)
		if not d:
			continue
		for n in _NAMES:
			if d.get(n) is originals[n]:
				swaps.append((d, n, originals[n]))
				d[n] = fakes[n]
	previous = frappe.flags.get("current_date")
	try:
		yield
	finally:
		for d, n, fn in swaps:
			d[n] = fn
		frappe.flags.current_date = previous
		_state["now"] = None


def set_time(when):
	if not isinstance(when, _dt.datetime):
		raise TypeError("set_time needs a datetime")
	_state["now"] = when
	frappe.flags.current_date = when.date().isoformat()


def current():
	return _state["now"]
