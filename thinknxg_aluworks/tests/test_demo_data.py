import datetime as dt
import unittest

from thinknxg_aluworks.demo import data as D
from thinknxg_aluworks.setup.layouts import LAYOUTS


class TestDemoData(unittest.TestCase):
	def test_openings_are_consistent_with_the_masters(self):
		layouts = {l[0] for l in LAYOUTS} | {l[0] for l in D.LAYOUT_EXTRA}
		glass = {g[0] for g in D.GLASS}
		for key, p in D.PROJECTS.items():
			refs = set()
			self.assertIn(p["customer"], D.CUSTOMERS, key)
			for ref, bld, floor, room, cat, sk, layout, w, h, qty, g, fin, inst, direction, disc in p["openings"]:
				self.assertNotIn(ref, refs, f"{key} repeats opening {ref}")
				refs.add(ref)
				name, category, op, code, minw, maxw, minh, maxh, kg, waste = D.SYSTEMS[sk]
				self.assertIn(layout, layouts, ref)
				self.assertIn(g, glass, ref)
				self.assertTrue(minw <= w <= maxw and minh <= h <= maxh, f"{ref} is outside the {code} series range")
				self.assertGreater(qty, 0)
				self.assertLess(fin, len(D.FINISHES))
				self.assertLessEqual(disc, 10, f"line discount on {ref} would need approval")

	def test_timeline_stays_in_the_past(self):
		last = max(dt.datetime.strptime(p["start"], "%Y-%m-%d") + dt.timedelta(days=int(D.OFFSETS["service"] * p["scale"]) + 8) for p in D.PROJECTS.values() if p["until"] == "service")
		self.assertLess(last, dt.datetime(2026, 12, 7))

	def test_milestones_are_in_order(self):
		o = D.OFFSETS
		order = ["enquiry", "followup1", "survey", "config", "estimate", "est_approve", "quote", "issue", "accept", "requirement", "po", "receipt", "production", "release", "issue_materials", "fab_start", "glazing", "ready", "dispatch", "deliver", "install_job", "install_start", "snag", "snag_fix", "handover", "service"]
		days = [o[k] for k in order]
		self.assertEqual(days, sorted(days))

	def test_catalogue_is_complete(self):
		codes = [p[0] for p in D.PROFILES]
		self.assertEqual(len(codes), len(set(codes)))
		for code, system, *_ in D.PROFILES:
			self.assertIn(system, D.SYSTEMS)
		self.assertEqual(len({u[1] for u in D.USERS.values()}), len(D.USERS))
		self.assertEqual(D.COMPANY["trn"][:3], "100")
		self.assertEqual(len(D.COMPANY["trn"]), 15)
		for c in D.CUSTOMERS.values():
			self.assertEqual(len(c[4]), 15)
