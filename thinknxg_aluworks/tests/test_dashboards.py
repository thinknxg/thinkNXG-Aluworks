import json
import os
import unittest

from thinknxg_aluworks import hooks  # noqa: F401  (the app imports)


class TestDashboardFiles(unittest.TestCase):
	def files(self, kind):
		base = os.path.join(os.path.dirname(os.path.dirname(__file__)), "aluworks_foundation", kind)
		out = []
		for root, _dirs, names in os.walk(base):
			out.extend(os.path.join(root, n) for n in names if n.endswith(".json"))
		return out

	def test_cards_and_charts_exist_and_parse(self):
		cards, charts = self.files("number_card"), self.files("dashboard_chart")
		self.assertEqual((len(cards), len(charts)), (16, 10))
		for p in cards + charts:
			json.load(open(p))

	def test_every_card_counts_an_aluworks_doctype_with_valid_filters(self):
		for p in self.files("number_card"):
			d = json.load(open(p))
			if d["type"] == "Report":
				# a card that adds up one column of a variance report
				self.assertEqual((d["report_function"], d["is_standard"]), ("Sum", 1))
				self.assertTrue(d["report_name"].startswith("NXG ") and d["report_field"])
				self.assertIsInstance(json.loads(d["filters_json"]), dict)
				continue
			self.assertEqual((d["function"], d["type"], d["is_standard"]), ("Count", "Document Type", 1))
			self.assertTrue(d["document_type"].startswith("NXG "))
			for f in json.loads(d["filters_json"]):
				self.assertEqual(f[0], d["document_type"])
				self.assertEqual(len(f), 4)

	def test_chart_names_match_their_folder(self):
		for p in self.files("dashboard_chart"):
			d = json.load(open(p))
			self.assertEqual(os.path.basename(p), d["name"].replace(" ", "_").lower() + ".json")
