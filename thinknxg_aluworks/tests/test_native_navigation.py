import json
import os
import unittest

APP_DIR = os.path.dirname(os.path.dirname(__file__))


def _load(path):
	with open(path) as handle:
		return json.load(handle)


class TestNativeNavigation(unittest.TestCase):
	def setUp(self):
		from thinknxg_aluworks.config.native_navigation import NATIVE, targets

		self.native, self.targets = NATIVE, targets()
		self.sidebars = {}
		self.workspace = None
		for root, _d, names in os.walk(APP_DIR):
			for n in names:
				if not n.endswith(".json"):
					continue
				p = os.path.join(root, n)
				if "/sidebar/" in p:
					d = _load(p)
					self.sidebars[d["module"]] = d
				elif "/workspace/" in p:
					self.workspace = _load(p)

	def test_each_native_document_sits_in_one_module_only(self):
		seen = [(t, x) for _m, _g, (_l, t, x) in self.targets]
		self.assertEqual(len(seen), len(set(seen)))

	def test_every_module_sidebar_lists_its_native_documents_once(self):
		for module, groups in self.native.items():
			items = [(i["link_type"], i["link_to"]) for i in self.sidebars[module]["items"] if i["type"] == "Link" and not i.get("hidden")]
			self.assertEqual(len(items), len(set(items)), module)
			for _g, rows in groups:
				for _label, kind, target in rows:
					self.assertIn((kind, target), items, f"{module}: {target}")

	def test_a_document_with_an_aluworks_equivalent_has_no_menu_entry(self):
		from thinknxg_aluworks.config.native_navigation import hidden_targets

		visible = {(i["link_type"], i["link_to"]) for s in self.sidebars.values() for i in s["items"] if i["type"] == "Link"}
		workspace = {(l["link_type"], l["link_to"]) for l in self.workspace["links"] if l.get("type") == "Link"}
		shortcuts = {s["link_to"] for s in self.workspace["shortcuts"]}
		for module, (_label, kind, target) in hidden_targets():
			self.assertIn(module, self.sidebars)
			self.assertNotIn((kind, target), visible, target)
			self.assertNotIn((kind, target), workspace, target)
			self.assertNotIn(target, shortcuts, target)
		hidden = {t for _m, (_l, _k, t) in hidden_targets()}
		for competing in ("Quotation", "Delivery Note", "Quality Inspection", "Work Order", "Lead"):
			self.assertIn(competing, hidden)
		listed = {t for _m, _g, (_l, _k, t) in self.targets}
		self.assertFalse(hidden & listed)

	def test_every_listed_document_is_owned_by_its_module(self):
		for module, sidebar in self.sidebars.items():
			for i in sidebar["items"]:
				if i["type"] == "Link" and i["link_type"] in ("DocType", "Report") and i["link_to"] and i["label"] != "Home":
					if i["link_type"] == "DocType":
						self.assertEqual(i.get("is_default_module"), 1, f"{module}: {i['link_to']}")

	def test_no_sidebar_lists_another_modules_native_document(self):
		owner = {(t, x): m for m, _g, (_l, t, x) in self.targets}
		for module, sidebar in self.sidebars.items():
			for i in sidebar["items"]:
				if i["type"] == "Link" and (i["link_type"], i["link_to"]) in owner:
					self.assertEqual(owner[(i["link_type"], i["link_to"])], module, i["link_to"])

	def test_the_workspace_has_a_card_link_for_every_native_document(self):
		links = [(l["link_type"], l["link_to"]) for l in self.workspace["links"] if l.get("type") == "Link"]
		for _m, _g, (_l, kind, target) in self.targets:
			self.assertIn((kind, target), links, target)
		labels = [l["label"] for l in self.workspace["links"] if l.get("type") == "Card Break"]
		self.assertEqual(len(labels), len(set(labels)))
		shortcut_labels = [s["label"] for s in self.workspace["shortcuts"]]
		self.assertEqual(len(shortcut_labels), len(set(shortcut_labels)))

	def test_every_shortcut_block_has_its_shortcut(self):
		blocks = {b["data"]["shortcut_name"] for b in json.loads(self.workspace["content"]) if b["type"] == "shortcut"}
		self.assertEqual(blocks, {s["label"] for s in self.workspace["shortcuts"]})

	def test_the_dock_still_reaches_every_module(self):
		dock = [_load(os.path.join(r, n)) for r, _d, ns in os.walk(os.path.join(APP_DIR, "dock")) for n in ns if n.endswith(".json")][0]
		self.assertEqual(sorted(i["link_to"] for i in dock["items"]), sorted(self.sidebars))


class TestDocLinks(unittest.TestCase):
	def test_single_value(self):
		from thinknxg_aluworks.utils.doclinks import single_value

		self.assertEqual(single_value(["B1", None, "B1"]), "B1")
		self.assertIsNone(single_value(["B1", "B2"]))
		self.assertIsNone(single_value([None, ""]))
		self.assertIsNone(single_value([]))

	def test_every_source_table_is_known(self):
		from thinknxg_aluworks.utils.doclinks import SOURCES

		self.assertEqual(set(SOURCES), {"Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"})


class TestDashboardMerge(unittest.TestCase):
	def test_merge_keeps_thinknxg_erp_groups_and_adds_ours(self):
		from thinknxg_aluworks import dashboards

		base = {"fieldname": "project", "transactions": [{"label": "Material", "items": ["Material Request"]}], "non_standard_fieldnames": {"X": "y"}}
		out = dashboards.merge(base, "Project")
		labels = [g["label"] for g in out["transactions"]]
		self.assertEqual(labels[0], "Material")
		self.assertIn("Aluworks", labels)
		self.assertEqual(out["fieldname"], "project")
		self.assertEqual(out["non_standard_fieldnames"]["X"], "y")

	def test_merge_twice_does_not_duplicate(self):
		from thinknxg_aluworks import dashboards

		once = dashboards.merge({"fieldname": "project"}, "Project")
		twice = dashboards.merge(once, "Project")
		for g in twice["transactions"]:
			self.assertEqual(len(g["items"]), len(set(g["items"])))
