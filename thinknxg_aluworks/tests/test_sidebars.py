import json
import os
import unittest

APP_DIR = os.path.dirname(os.path.dirname(__file__))


def _load(path):
	with open(path) as handle:
		return json.load(handle)


def _files(*parts):
	out = []
	for root, _d, names in os.walk(os.path.join(APP_DIR, *parts)):
		out.extend(os.path.join(root, n) for n in names if n.endswith(".json"))
	return out


def _doctype_and_report_names():
	doctypes, reports, modules = set(), set(), set()
	for p in _files():
		if "/doctype/" in p and p.endswith(".json") and os.path.basename(p) == os.path.basename(os.path.dirname(p)) + ".json":
			d = _load(p)
			if d.get("doctype") == "DocType":
				doctypes.add(d["name"])
		if "/report/" in p:
			d = _load(p)
			if d.get("doctype") == "Report":
				reports.add(d["name"])
	return doctypes, reports


def _lines(path):
	with open(path) as handle:
		return handle.read().splitlines()


class TestSidebarAndDock(unittest.TestCase):
	def setUp(self):
		self.sidebars = [_load(p) for p in _files() if "/sidebar/" in p]
		self.dock = [_load(p) for p in _files("dock")]
		self.modules = [m.strip() for m in _lines(os.path.join(APP_DIR, "modules.txt")) if m.strip()]

	def test_one_sidebar_per_module_and_one_dock(self):
		self.assertEqual(sorted(s["module"] for s in self.sidebars), sorted(self.modules))
		self.assertEqual(len(self.dock), 1)
		self.assertEqual(self.dock[0]["app"], "thinknxg_aluworks")

	def test_the_dock_points_at_every_sidebar(self):
		self.assertEqual(sorted(i["link_to"] for i in self.dock[0]["items"]), sorted(s["title"] for s in self.sidebars))
		self.assertTrue(all(i["link_type"] == "Sidebar" for i in self.dock[0]["items"]))

	def test_every_sidebar_link_resolves(self):
		doctypes, reports = _doctype_and_report_names()
		from thinknxg_aluworks.config.native_navigation import hidden_targets, targets

		for _m, _g, (_l, _k, _t) in targets():
			(doctypes if _k == "DocType" else reports).add(_t)
		for _m, (_l, _k, _t) in hidden_targets():
			doctypes.add(_t)
		workspaces = {_load(p)["name"] for p in _files() if "/workspace/" in p}
		for s in self.sidebars:
			self.assertEqual(s["items"][0]["link_type"], "Workspace")
			for i in s["items"]:
				if i["type"] != "Link":
					continue
				known = {"DocType": doctypes, "Report": reports, "Workspace": workspaces}[i["link_type"]]
				self.assertIn(i["link_to"], known, f"{s['title']}: {i['label']}")

	def test_no_child_table_is_listed(self):
		for p in _files():
			if "/doctype/" in p:
				d = _load(p)
				if d.get("doctype") == "DocType" and d.get("istable"):
					for s in self.sidebars:
						self.assertNotIn(d["name"], [i.get("link_to") for i in s["items"]])
