"""Loads the UAE demonstration dataset (Gulf Glass and Aluminium LLC).

	bench --site <site> execute thinknxg_aluworks.demo.loader.load_demo

Every document is created through the application's own services, as the user who would do it, on a simulated clock, so
numbering, dates, approvals and audit trails come out as they would over a year of real use. The load is idempotent: it
stops with a message when the demo company's data is already present.
"""

import datetime as dt
from datetime import timedelta

import frappe
from frappe.utils import flt

from thinknxg_aluworks.workflows.service import apply as workflow

from . import data as D
from . import masters as M
from .clock import set_time, simulated_clock

RANK = ["enquiry", "estimate", "approval", "issued", "lost", "fabrication", "install", "snagging", "handover", "service"]
PO_GROUP = {"AL-": 0, "GL-": 1, "HW-": 2, "ACC": 3}


def reach(p, level):
	return RANK.index(p["until"]) >= RANK.index(level)


def item_supplier(item_code):
	if item_code.startswith("AL-"):
		return D.SUPPLIERS[0][0]
	if item_code.startswith("GL-"):
		return D.SUPPLIERS[1][0]
	if item_code.startswith("HW-"):
		return D.SUPPLIERS[2][0]
	return D.SUPPLIERS[3][0]


class Runner:
	def __init__(self):
		self.users = {k: v[1] for k, v in D.USERS.items()}
		self.state = {}
		self.cust = {k: v[0] for k, v in D.CUSTOMERS.items()}
		self.log = []
		self.sheet = frappe.db.get_value("NXG Cost Sheet", {"sheet_name": "GGA Rates 2026", "docstatus": 1})
		self.company = M.company_name()
		self.ab = M.abbr()

	# ------------------------------------------------------------------ helpers
	def sys_name(self, key):
		return D.SYSTEMS[key][0]

	def series(self, key):
		return f"{D.SYSTEMS[key][0]}-{D.SYSTEMS[key][3]}"

	def S(self, pkey):
		return self.state.setdefault(pkey, {"configs": {}})

	# ------------------------------------------------------------------ sales
	def enquiry(self, pkey, p):
		s = self.S(pkey)
		cust = self.cust[p["customer"]]
		c = D.CUSTOMERS[p["customer"]]
		groups = {}
		for o in p.get("openings", []):
			g = groups.setdefault((o[4], o[5]), [0, 0.0])
			g[0] += o[9]
			g[1] += o[7] * o[8] / 1e6 * o[9]
		items = [
			{"product_category": cat, "material_type": "Aluminium", "product_system": self.sys_name(sk), "description": f"{self.sys_name(sk)} - {cat.lower()} package", "approx_quantity": q, "approx_area_sqm": round(a, 1)}
			for (cat, sk), (q, a) in groups.items()
		]
		for cat, mat, system, desc, qty, area in p.get("enquiry_items", []):
			items.append({"product_category": cat, "material_type": mat, "product_system": system, "description": desc, "approx_quantity": qty, "approx_area_sqm": area})
		value = sum(a * 650 for q, a in groups.values()) or 45000
		doc = frappe.get_doc({
			"doctype": "NXG Enquiry", "company": self.company, "enquiry_date": frappe.utils.today(), "status": "Open",
			"sales_representative": self.users["sales"], "customer": cust, "customer_name": cust, "contact_person": c[5], "mobile_no": c[6], "email_id": c[7],
			"project_name": p["name"], "project_location": p["location"], "project_type": p["ptype"], "architect_consultant": p.get("consultant", ""),
			"contractor": p.get("contractor", ""), "material_type": "Aluminium", "expected_order_date": frappe.utils.add_days(frappe.utils.today(), 45),
			"estimated_project_value": round(value, -3), "items": items, "remarks": "Received by email with architectural drawings and a preliminary BOQ.",
		})
		doc.insert()
		s["enquiry"] = doc.name

	def follow_up(self, pkey, p, notes, mode="Call", status=None, nxt=None):
		s = self.S(pkey)
		doc = frappe.get_doc("NXG Enquiry", s["enquiry"])
		doc.append("follow_ups", {"follow_up_date": frappe.utils.today(), "mode": mode, "spoken_with": D.CUSTOMERS[p["customer"]][5], "notes": notes, "next_follow_up_date": nxt, "done_by": frappe.session.user})
		doc.last_contacted_on = frappe.utils.today()
		doc.next_follow_up_date = nxt
		if status:
			doc.status = status
		doc.save()

	def survey(self, pkey, p):
		s = self.S(pkey)
		rows = []
		for i, o in enumerate(p["openings"]):
			ref, bld, floor, room, cat, sk, layout, w, h, qty, glass, fin, inst, direction, disc = o
			rows.append({
				"opening_series": p.get("series") or f"GGA{pkey[1:].zfill(2)}",
				"building": bld, "floor": floor, "room": room, "product_category": cat, "quantity": qty, "unit": "mm",
				"width": w + (i % 3) * 5 - 5, "height": h, "product_system": self.sys_name(sk), "product_series": self.series(sk),
				"wall_thickness_mm": 200, "sill_level_mm": 900 if cat == "Window" else 0, "lintel_level_mm": 2400 if cat == "Window" else h + 100,
				"installation_type": inst, "opening_direction": direction, "frame_requirement": "Frame Required",
				"site_conditions": "Plastered reveals, level within tolerance" if i % 2 == 0 else "Rough blockwork, plaster to be completed by main contractor",
			})
		c = D.CUSTOMERS[p["customer"]]
		doc = frappe.get_doc({
			"doctype": "NXG Site Survey", "enquiry": s["enquiry"], "company": self.company, "survey_date": frappe.utils.today(),
			"surveyor": self.users["survey"], "site_contact": c[5], "site_notes": p["survey_notes"], "measurements": rows,
			"customer_approval": 1, "customer_approved_by": c[5], "customer_approval_date": frappe.utils.today(),
		})
		doc.insert()
		doc.submit()
		s["survey"] = doc.name
		# the opening numbers are generated (series - category code - sequence); later steps use the short demo keys
		numbers = {r.opening_ref: r.name for r in frappe.get_all("NXG Project Opening", {"enquiry": s["enquiry"]}, ["name", "opening_ref"])}
		s["refmap"] = {o[0]: doc.measurements[i].opening_ref for i, o in enumerate(p["openings"])}
		s["openings"] = {key: numbers[number] for key, number in s["refmap"].items()}

	def configure(self, pkey, p):
		s = self.S(pkey)
		for o in p["openings"]:
			ref, bld, floor, room, cat, sk, layout, w, h, qty, glass, fin, *_ = o
			doc = frappe.get_doc({
				"doctype": "NXG Product Configuration", "project_opening": s["openings"][ref], "product_system": self.sys_name(sk), "product_series": self.series(sk),
				"layout_template": layout, "colour_finish": D.FINISHES[fin][0], "glass_specification": glass,
			})
			doc.insert()
			if pkey == "P1" and ref == p["openings"][0][0]:
				# a quantity typed in by the designer (one spare handle set); it is kept whenever the configuration is calculated again
				row = next((c for c in doc.components if c.component_kind == "Hardware"), None)
				if row:
					row.qty = flt(row.qty) + 1
					doc.flags.ignore_permissions = True
					doc.save()
			workflow("NXG Product Configuration", doc.name, "Approve")
			s["configs"][ref] = doc.name
			if pkey == "P1" and ref == p["openings"][0][0]:
				from thinknxg_aluworks.api.configurator import save_template

				doc.reload()
				save_template(doc.as_dict(), "GGA Sliding Window Standard", "Three-panel sliding window with the standard finish and low-E glass")

	def estimate(self, pkey, p):
		s = self.S(pkey)
		values = {"doctype": "NXG Estimate", "enquiry": s["enquiry"], "cost_sheet": self.sheet, "estimate_date": frappe.utils.today(), "notes": "Priced from the GGA 2026 rate card."}
		if p["until"] == "approval":
			# project-specific pricing: one Aluminium rate for every profile of this estimate, a contingency amount, and labour/transport quantities per opening series
			values.update({
				"notes": "Priced from the GGA 2026 rate card, with this project's own aluminium rate and contingency.",
				"contingency_amount": 2500,
				# the first two openings carry their own labour and transport (quantity x rate); the others follow the cost sheet
				"opening_rates": [
					{"project_opening": s["openings"][o[0]], "labour_quantity": lq, "labour_per_opening": lr, "transport_quantity": 1, "transport_per_opening": tr}
					for o, (lq, lr, tr) in zip(p["openings"][:2], ((2, 180, 60), (2, 210, 85)))
				],
				"rate_overrides": [{"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Kg", "rate": round(D.PROFILE_COST_RATE_KG * 1.04, 2),
									"reason": "Aluminium billet price rise since the rate card date"}],
			})
		doc = frappe.get_doc(values)
		doc.flags.ignore_permissions = True
		if values.get("rate_overrides"):
			# only a Costing Manager may change a project's rates
			previous = frappe.session.user
			frappe.set_user(self.users["costing"])
			try:
				doc.insert()
			finally:
				frappe.set_user(previous)
		else:
			doc.insert()
		s["estimate"] = doc.name
		frappe.db.set_value("NXG Enquiry", s["enquiry"], "status", "Estimation")

	def approve_estimate(self, pkey, p):
		workflow("NXG Estimate", self.S(pkey)["estimate"], "Approve")

	def quote(self, pkey, p):
		s = self.S(pkey)
		items = [{"project_opening": s["openings"][o[0]], "discount_percent": o[14]} for o in p["openings"]]
		doc = frappe.get_doc({
			"doctype": "NXG Quotation", "enquiry": s["enquiry"], "estimate": s["estimate"], "quotation_date": frappe.utils.today(),
			"additional_discount_percent": p["discount"], "items": items, "expected_delivery_date": frappe.utils.add_days(frappe.utils.today(), 120),
			"terms": "Prices in AED, exclusive of VAT, which is added at 5%. Payment: " + p["payment_terms"] + ". Validity 30 days. Installation includes sealing and making good to the aluminium work only.",
		})
		doc.insert()
		s["quotation"] = doc.name

	def request_approval(self, pkey, p):
		workflow("NXG Quotation", self.S(pkey)["quotation"], "Request Approval")

	def approve_quote(self, pkey, p):
		workflow("NXG Quotation", self.S(pkey)["quotation"], "Approve")

	def issue(self, pkey, p):
		from thinknxg_aluworks.api.quotation import issue_quotation

		issue_quotation(self.S(pkey)["quotation"])

	def reject(self, pkey, p):
		from thinknxg_aluworks.api.quotation import reject_quotation

		reason = frappe.db.get_value("Quotation Lost Reason", {"order_lost_reason": "Price"}) or frappe.db.get_value("Quotation Lost Reason", {})
		reject_quotation(self.S(pkey)["quotation"], reason, "Customer awarded the work to a competitor 11 percent lower.")
		frappe.db.set_value("NXG Enquiry", self.S(pkey)["enquiry"], {"status": "Lost", "lost_reason": reason, "lost_remarks": "Awarded to a competitor on price."})

	def accept(self, pkey, p):
		from thinknxg_aluworks.api.quotation import accept_quotation

		s = self.S(pkey)
		so = accept_quotation(s["quotation"], frappe.utils.add_days(frappe.utils.today(), 100))["sales_order"]
		doc = frappe.get_doc("Sales Order", so)
		doc.po_no = f"{D.CUSTOMERS[p['customer']][4][-6:]}/{frappe.utils.today()[:4]}/{abs(hash(pkey)) % 900 + 100}"
		doc.po_date = frappe.utils.today()
		doc.flags.ignore_permissions = True
		doc.save()
		s["so"] = so

	def submit_so(self, pkey, p):
		doc = frappe.get_doc("Sales Order", self.S(pkey)["so"])
		doc.flags.ignore_permissions = True
		doc.submit()

	# ------------------------------------------------------------------ money
	def _pe(self, doctype, name, amount, mode_ref):
		from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

		pe = get_payment_entry(doctype, name, party_amount=amount)
		pe.mode_of_payment = "Wire Transfer"
		pe.reference_no = mode_ref
		pe.reference_date = frappe.utils.today()
		pe.flags.ignore_permissions = True
		pe.insert()
		pe.submit()
		return pe.name

	def advance(self, pkey, p):
		s = self.S(pkey)
		total = frappe.db.get_value("Sales Order", s["so"], "grand_total")
		s["advance_pe"] = self._pe("Sales Order", s["so"], round(flt(total) * 0.30, 2), f"TT-{abs(hash(pkey + 'a')) % 90000 + 10000}")

	def invoice(self, pkey, p):
		from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice

		s = self.S(pkey)
		dn = frappe.db.get_value("NXG Dispatch Note", s["note"], "delivery_note")
		si = make_sales_invoice(dn)
		si.set_posting_time = 1
		si.posting_date = frappe.utils.today()
		si.due_date = frappe.utils.add_days(frappe.utils.today(), 30)
		si.flags.ignore_permissions = True
		si.set_advances()
		si.insert()
		si.submit()
		s["invoice"] = si.name

	def pay(self, pkey, p, share):
		s = self.S(pkey)
		grand = flt(frappe.db.get_value("Sales Invoice", s["invoice"], "grand_total"))
		out = flt(frappe.db.get_value("Sales Invoice", s["invoice"], "outstanding_amount"))
		want = out if share is None else min(out, round(grand * share, 2))
		if want > 0:
			self._pe("Sales Invoice", s["invoice"], want, f"TT-{abs(hash(pkey + str(share))) % 90000 + 10000}")

	# ------------------------------------------------------------------ materials and purchasing
	def requirement(self, pkey, p):
		from thinknxg_aluworks.api import procurement as api

		s = self.S(pkey)
		s["req"] = api.create_requirement(s["so"])
		out = api.plan_requirement(s["req"])
		s["short"] = out.get("short_items", 0)
		if s["short"] and not p.get("boq"):
			s["mr"] = api.request_materials(s["req"]).get("material_request")

	# ------------------------------------------------------------------ BOQ and budget
	def boq_prepare(self, pkey, p):
		from thinknxg_aluworks.api import boq as api

		s = self.S(pkey)
		if not s.get("short"):
			return
		s["boq"] = api.create_boq_from_requirement(s["req"])
		workflow("NXG Project BOQ", s["boq"], "Send for Review")

	def boq_review(self, pkey, p):
		from thinknxg_aluworks.api import boq as api

		if self.S(pkey).get("boq"):
			workflow("NXG Project BOQ", self.S(pkey)["boq"], "Send for Approval")

	def boq_approve(self, pkey, p):
		from thinknxg_aluworks.api import boq as api

		if self.S(pkey).get("boq"):
			workflow("NXG Project BOQ", self.S(pkey)["boq"], "Approve")

	def boq_request(self, pkey, p):
		from thinknxg_aluworks.api import boq as api

		s = self.S(pkey)
		if s.get("boq"):
			s["mr"] = api.create_material_request(s["boq"]).get("material_request")
			mr = frappe.get_doc("Material Request", s["mr"])
			mr.flags.ignore_permissions = True
			mr.submit()

	def budget_create(self, pkey, p):
		from thinknxg_aluworks.api import budget as api

		s = self.S(pkey)
		if s.get("boq"):
			s["budget"] = api.create_budget_from_boq(s["boq"])
			if isinstance(s["budget"], dict):
				s["budget"] = s["budget"].get("name") or s["budget"].get("budget")
			workflow("NXG Project Budget", s["budget"], "Send for Review")

	def budget_review(self, pkey, p):
		from thinknxg_aluworks.api import budget as api

		if self.S(pkey).get("budget"):
			workflow("NXG Project Budget", self.S(pkey)["budget"], "Send for Approval")

	def budget_approve(self, pkey, p):
		from thinknxg_aluworks.api import budget as api

		if self.S(pkey).get("budget"):
			workflow("NXG Project Budget", self.S(pkey)["budget"], "Approve")

	def budget_refresh(self, pkey, p):
		from thinknxg_aluworks.api import budget as api

		if self.S(pkey).get("budget"):
			api.refresh_costs(self.S(pkey)["budget"])

	def purchase(self, pkey, p):
		s = self.S(pkey)
		if not s.get("mr"):
			return
		mr = frappe.get_doc("Material Request", s["mr"])
		by = {}
		for it in mr.items:
			by.setdefault(item_supplier(it.item_code), []).append(it)
		s["pos"] = []
		for supplier, its in by.items():
			po = frappe.get_doc({
				"doctype": "Purchase Order", "supplier": supplier, "company": self.company, "transaction_date": frappe.utils.today(),
				"schedule_date": frappe.utils.add_days(frappe.utils.today(), 7), "currency": "AED",
				"items": [{"item_code": i.item_code, "qty": i.qty, "uom": i.uom, "schedule_date": frappe.utils.add_days(frappe.utils.today(), 7),
						   "warehouse": i.warehouse or f"Stores - {self.ab}", "rate": round(flt(frappe.db.get_value("Item", i.item_code, "valuation_rate")) * 1.04, 2),
						   "material_request": mr.name, "material_request_item": i.name, "project": i.project or None} for i in its],
			})
			po.taxes_and_charges = frappe.db.get_value("Purchase Taxes and Charges Template", {"company": self.company}, "name")
			po.flags.ignore_permissions = True
			po.insert()
			if po.taxes_and_charges:
				po.set_taxes()
				po.save()
			po.submit()
			s["pos"].append(po.name)

	def receive(self, pkey, p):
		from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_invoice, make_purchase_receipt

		s = self.S(pkey)
		s["prs"] = []
		for po in s.get("pos", []):
			pr = make_purchase_receipt(po)
			pr.set_posting_time = 1
			pr.posting_date = frappe.utils.today()
			pr.flags.ignore_permissions = True
			pr.insert()
			pr.submit()
			s["prs"].append(pr.name)

	def bill(self, pkey, p):
		from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice as pr_invoice

		s = self.S(pkey)
		s["pinv"] = []
		for prn in s.get("prs", []):
			pi = pr_invoice(prn)
			pi.set_posting_time = 1
			pi.posting_date = frappe.utils.today()
			pi.bill_no = f"INV-{abs(hash(prn)) % 90000 + 10000}"
			pi.bill_date = frappe.utils.today()
			pi.flags.ignore_permissions = True
			pi.insert()
			pi.submit()
			s["pinv"].append(pi.name)

	def pay_suppliers(self, pkey, p):
		from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

		for pi in self.S(pkey).get("pinv", []):
			pe = get_payment_entry("Purchase Invoice", pi)
			pe.mode_of_payment = "Wire Transfer"
			pe.reference_no = f"PAY-{abs(hash(pi)) % 90000 + 10000}"
			pe.reference_date = frappe.utils.today()
			pe.flags.ignore_permissions = True
			pe.insert()
			pe.submit()

	# ------------------------------------------------------------------ production
	def production(self, pkey, p):
		from thinknxg_aluworks.api import production as api

		s = self.S(pkey)
		s["po_order"] = api.create_production_order(s["so"])
		frappe.db.set_value("NXG Production Order", s["po_order"], "issue_warehouse", f"Stores - {self.ab}")
		api.plan_cutting(s["po_order"])

	def release(self, pkey, p):
		from thinknxg_aluworks.api import production as api

		api.release_cutting(self.S(pkey)["po_order"])

	def issue_materials(self, pkey, p):
		from thinknxg_aluworks.api import production as api

		api.issue_materials(self.S(pkey)["po_order"])

	def stage(self, pkey, p, ref, stage):
		from thinknxg_aluworks.api import production as api

		s = self.S(pkey)
		api.set_stage(s["po_order"], s.get("refmap", {}).get(ref, ref), stage)

	def inspect(self, pkey, p, ref, stage, fail_first=False):
		from thinknxg_aluworks.api import quality as api

		s = self.S(pkey)
		opening = s["openings"][ref]
		from .clock import current
		for attempt in (1, 2) if fail_first else (1,):
			if attempt == 2:
				set_time(current() + timedelta(days=1, hours=1))
			name = api.create_inspection(s["po_order"], opening, stage)
			insp = frappe.get_doc("NXG QC Inspection", name)
			bad = fail_first and attempt == 1
			for i, line in enumerate(insp.lines):
				if line.check_type == "Measurement":
					line.measured_value = (line.target_value or 0) + (line.tolerance * 3 if bad and i == 0 else ((i % 3) - 1) * min(line.tolerance, 1.0))
				else:
					line.result = "Fail" if bad and i == 1 else "Pass"
					if bad and i == 1:
						line.remarks = "Sealant missing at one corner joint, reworked"
			insp.remarks = "Rework required, re-inspect" if bad else "All checks within tolerance"
			insp.save()
			api.complete_inspection(name)

	# ------------------------------------------------------------------ delivery and installation
	def dispatch(self, pkey, p, seq):
		from thinknxg_aluworks.api import delivery as api

		s = self.S(pkey)
		name = api.create_dispatch_note(s["so"])
		doc = frappe.get_doc("NXG Dispatch Note", name)
		doc.vehicle_no = ["DXB K 48213", "SHJ 2 61874", "AUH 15 30421", "AJM B 7721"][seq % 4]
		doc.driver_name = ["Abdul Rahman", "Tariq Mehmood", "Nasser Ali"][seq % 3]
		doc.driver_phone = "+971 50 555 02%02d" % (40 + seq)
		doc.delivery_address = f"{p['name']}, {p['location']}. Site office gate 2, unloading 07:00 to 16:00."
		doc.save()
		out = api.dispatch(name)
		dn = frappe.get_doc("Delivery Note", out["delivery_note"])
		dn.flags.ignore_permissions = True
		dn.submit()
		s["note"] = name
		s.setdefault("notes", []).append(name)

	def deliver(self, pkey, p):
		from thinknxg_aluworks.api import delivery as api

		api.deliver(self.S(pkey)["note"], D.CUSTOMERS[p["customer"]][5] + " (site representative)")

	def install_job(self, pkey, p):
		from thinknxg_aluworks.api import delivery as api

		s = self.S(pkey)
		name = api.create_installation_job(s["so"])
		doc = frappe.get_doc("NXG Installation Job", name)
		doc.supervisor = self.users["install"]
		doc.scheduled_start = frappe.utils.today()
		doc.scheduled_end = frappe.utils.add_days(frappe.utils.today(), 35)
		doc.site_address = f"{p['name']}, {p['location']}"
		doc.save()
		s["job"] = name

	def install(self, pkey, p, ref, status):
		from thinknxg_aluworks.api import delivery as api

		s = self.S(pkey)
		api.set_install_status(s["job"], s.get("refmap", {}).get(ref, ref), status)

	def snag(self, pkey, p, ref, text, severity):
		from thinknxg_aluworks.api import delivery as api

		s = self.S(pkey)
		s.setdefault("snags", []).append(api.add_snag(s["job"], text, severity, s["openings"][ref]))

	def fix_snag(self, pkey, p, index, text):
		from thinknxg_aluworks.api import delivery as api

		api.fix_snag(self.S(pkey)["snags"][index], text)

	def close_snag(self, pkey, p, index):
		from thinknxg_aluworks.api import delivery as api

		api.close_snag(self.S(pkey)["snags"][index])

	def handover(self, pkey, p):
		from thinknxg_aluworks.api import delivery as api

		api.hand_over(self.S(pkey)["job"], D.CUSTOMERS[p["customer"]][5], "Operation of all sashes demonstrated. Keys, handles and maintenance guide handed over. Customer acceptance signed on site.")

	def service(self, pkey, p):
		from thinknxg_aluworks.api import aftersales as api

		s = self.S(pkey)
		comp, text, prio = p["service"]
		ref = s.get("refmap", {}).get(p["openings"][0][0], p["openings"][0][0])
		warranty = frappe.db.get_value("NXG Warranty", {"installation_job": s["job"], "opening_ref": ref})
		s["request"] = api.create_service_request(warranty, comp, text, prio)

	def service_visit(self, pkey, p):
		from thinknxg_aluworks.api import aftersales as api

		s = self.S(pkey)
		api.schedule_visit(s["request"], frappe.utils.add_days(frappe.utils.today(), 2), D.USERS["service"][0])
		api.set_service_status(s["request"], "In Progress")

	def service_done(self, pkey, p):
		from thinknxg_aluworks.api import aftersales as api

		req = frappe.get_doc("NXG Service Request", self.S(pkey)["request"])
		visit = req.visits[-1]
		visit.work_done = "Removed the failed sealed unit, fitted a new 6T+12Ar+6T unit with fresh gaskets and setting blocks, cleaned the frame."
		visit.parts_used = "1 x IGU Low-E 6T+12Ar+6T, 1 x silicone cartridge, EPDM gasket"
		visit.hours = 3.5
		req.save()
		api.set_service_status(self.S(pkey)["request"], "Resolved", "Sealed unit replaced under warranty. Frame and gaskets checked, no further defects.")

	# ------------------------------------------------------------------ revisions
	def revision_scope(self, pkey, p):
		"""The project manager records and submits a client variation as a Project Revision."""
		from thinknxg_aluworks.api import revision as api

		s = self.S(pkey)
		if not s.get("boq"):
			return
		project = frappe.db.get_value("NXG Project BOQ", s["boq"], "project")
		doc = frappe.get_doc({"doctype": "NXG Project Revision", "project": project, "revision_type": "Client Variation",
							  "reason": "Client asked for extra fixed panels on the lower floor.", "summary": "Additional glazed panels."}).insert()
		s["project_revision"] = doc.name
		workflow("NXG Project Revision", doc.name, "Send for Approval")

	def revision_scope_approve(self, pkey, p):
		from thinknxg_aluworks.api import revision as api

		if self.S(pkey).get("project_revision"):
			workflow("NXG Project Revision", self.S(pkey)["project_revision"], "Approve")

	def revision_boq(self, pkey, p):
		"""The design engineer raises the quantity of the first BOQ row under the approved revision."""
		from thinknxg_aluworks.api import boq_revision as api

		s = self.S(pkey)
		if not s.get("project_revision"):
			return
		name = api.create(s["boq"], "Extra panels for the client variation.")
		doc = frappe.get_doc("NXG BOQ Revision Request", name)
		doc.project_revision = s["project_revision"]
		row = doc.items[0]
		row.new_qty = round(row.old_qty * 1.15, 2)
		doc.save()
		s["boq_revision"] = name
		workflow("NXG BOQ Revision Request", name, "Send for Approval")

	def revision_boq_approve(self, pkey, p):
		from thinknxg_aluworks.api import boq_revision as api

		if self.S(pkey).get("boq_revision"):
			workflow("NXG BOQ Revision Request", self.S(pkey)["boq_revision"], "Approve")

	def revision_budget(self, pkey, p):
		"""Accounts proposes the budget change the BOQ revision justifies."""
		from thinknxg_aluworks.api import budget_revision as api

		s = self.S(pkey)
		if s.get("boq_revision"):
			s["budget_revision"] = api.create_for_boq_revision(s["boq_revision"])
			workflow("NXG Budget Revision Request", s["budget_revision"], "Send for Approval")

	def revision_budget_approve(self, pkey, p):
		from thinknxg_aluworks.api import budget_revision as api

		if self.S(pkey).get("budget_revision"):
			workflow("NXG Budget Revision Request", self.S(pkey)["budget_revision"], "Approve")

	def revision_cost(self, pkey, p):
		"""Site labour booked to the project, tagged with the Budget Head and the Project Revision, so the Project P&L has attributed figures."""
		from thinknxg_aluworks.budget.service import ensure_head, refresh_budget

		s = self.S(pkey)
		if not (s.get("project_revision") and s.get("budget")):
			return
		ensure_head("Labour", "Labour")
		project = frappe.db.get_value("NXG Project BOQ", s["boq"], "project")
		expense = frappe.db.get_value("Account", {"company": self.company, "is_group": 0, "root_type": "Expense", "account_type": ["in", ["", None, "Expense Account"]]}, "name")
		cash = frappe.db.get_value("Account", {"company": self.company, "is_group": 0, "account_type": "Cash"}, "name")
		if not (expense and cash):
			return
		cc = frappe.db.get_value("Company", self.company, "cost_center")
		je = frappe.get_doc({"doctype": "Journal Entry", "company": self.company, "posting_date": frappe.utils.today(), "user_remark": "Site labour for the client variation",
							 "project_revision": s["project_revision"], "accounts": [
			{"account": expense, "debit_in_account_currency": 2400, "project": project, "budget_head": "Labour", "cost_center": cc},
			{"account": cash, "credit_in_account_currency": 2400, "cost_center": cc}]})
		je.flags.ignore_permissions = True
		je.insert()
		je.submit()
		refresh_budget(s["budget"])

	def revision_pending(self, pkey, p):
		"""A BOQ revision waiting for approval, so the approval screens and reports show an open item."""
		from thinknxg_aluworks.api import boq_revision as api

		s = self.S(pkey)
		if not s.get("boq"):
			return
		name = api.create(s["boq"], "Client asked for a larger quantity on the second row; waiting for approval.")
		doc = frappe.get_doc("NXG BOQ Revision Request", name)
		row = doc.items[min(1, len(doc.items) - 1)]
		row.new_qty = round(row.old_qty * 1.1, 2)
		doc.save()
		workflow("NXG BOQ Revision Request", name, "Send for Approval")

	# ------------------------------------------------------------------ timeline
	def events(self, pkey, p):
		start = dt.datetime.strptime(p["start"], "%Y-%m-%d")
		scale = p["scale"]
		ev = []

		def at(off, hour=9):
			return start + timedelta(days=int(off), hours=hour)

		def add(off, user, fn, hour=9, **kw):
			ev.append((at(off, hour) + timedelta(minutes=len(ev)), pkey, user, fn, kw))

		O = {k: (v if k.endswith('_step') else int(round(v * scale))) for k, v in D.OFFSETS.items()}
		add(O["enquiry"], "sales", "enquiry", 9)
		add(O["followup1"], "sales", "follow_up", 11, notes="Called the client contact. Drawings and scope confirmed, site visit arranged.", status="Survey Pending", nxt=(at(O["survey"]).date() + timedelta(days=3)).isoformat())
		if not p["openings"]:
			add(O["followup1"] + 7, "sales", "follow_up", 15, notes="Client is comparing two suppliers. Sent company profile and sample finishes.", mode="Email", nxt=(at(O["followup1"] + 14).date()).isoformat())
			return ev
		add(O["survey"], "survey", "survey", 10)
		if not reach(p, "estimate"):
			return ev
		add(O["config"], "design", "configure", 14)
		add(O["estimate"], "estimator", "estimate", 11)
		if p["until"] == "estimate":
			return ev
		add(O["est_approve"], "costing", "approve_estimate", 10)
		add(O["quote"], "sales", "quote", 10)
		if p["until"] == "approval":
			add(O["quote"], "sales", "request_approval", 15)
			return ev
		add(O["issue"], "sales", "issue", 11)
		if p["until"] == "issued":
			return ev
		if p["until"] == "lost":
			add(O["issue"] + 21, "sales", "reject", 15)
			return ev
		add(O["accept"], "sales", "accept", 10)
		add(O["accept"], "sales_mgr", "submit_so", 12)
		add(O["accept"] + 3, "accounts", "advance", 11)
		add(O["requirement"], "purchase", "requirement", 10)
		if p.get("boq"):
			add(O["requirement"], "design", "boq_prepare", 12)
			add(O["requirement"], "pm", "boq_review", 14)
			add(O["requirement"], "mgmt", "boq_approve", 16)
			add(O["requirement"] + 1, "purchase", "boq_request", 9)
			add(O["requirement"] + 1, "accounts", "budget_create", 11)
			add(O["requirement"] + 1, "accounts", "budget_review", 12)
			add(O["requirement"] + 1, "mgmt", "budget_approve", 15)
		add(O["po"], "purchase", "purchase", 11)
		add(O["receipt"], "purchase", "receive", 10)
		add(O["receipt"] + 2, "accounts", "bill", 11)
		add(O["receipt"] + 12, "accounts", "pay_suppliers", 15)
		if p.get("boq"):
			add(O["receipt"] + 13, "accounts", "budget_refresh", 10)
			if pkey == "P1":
				add(O["receipt"] + 14, "pm", "revision_scope", 9)
				add(O["receipt"] + 14, "mgmt", "revision_scope_approve", 15)
				add(O["receipt"] + 15, "design", "revision_boq", 9)
				add(O["receipt"] + 15, "mgmt", "revision_boq_approve", 14)
				add(O["receipt"] + 16, "accounts", "revision_budget", 10)
				add(O["receipt"] + 16, "mgmt", "revision_budget_approve", 15)
				add(O["receipt"] + 17, "accounts", "revision_cost", 10)
			if pkey == "P2":
				add(O["receipt"] + 15, "design", "revision_pending", 9)
		add(O["production"], "planner", "production", 9)
		add(O["release"], "planner", "release", 14)
		add(O["issue_materials"] + 1, "store", "issue_materials", 9)
		refs = [o[0] for o in p["openings"]]
		fab_start, step = O["fab_start"], O["fab_step"]
		n = len(refs)
		fab_only = p["until"] == "fabrication"
		for i, ref in enumerate(refs):
			add(fab_start + i * step, "operator", "stage", 8, ref=ref, stage="Cutting")
			add(fab_start + i * step + 1, "operator", "stage", 13, ref=ref, stage="Fabrication")
			if fab_only and i >= 2:
				continue
			add(fab_start + i * step + 2, "qc", "inspect", 10, ref=ref, stage="Fabrication", fail_first=(i == 0 and pkey in ("P1", "P3")))
		glaze0 = O["glazing"]
		if fab_only:
			return ev
		for i, ref in enumerate(refs):
			add(glaze0 + i * step, "operator", "stage", 9, ref=ref, stage="Glazing")
			add(O["ready"] + i * step, "supervisor", "stage", 11, ref=ref, stage="Ready")
			add(O["ready"] + i * step, "qc", "inspect", 15, ref=ref, stage="Final")
		d0 = O["dispatch"] + n * step
		add(d0, "store", "dispatch", 8, seq=int(pkey[1:]))
		add(d0 + 1, "store", "deliver", 11)
		add(d0 + 1, "accounts", "invoice", 15)
		add(d0 + 14, "accounts", "pay", 11, share=0.60)
		add(d0 + 4, "install", "install_job", 9)
		inst0 = d0 + 6
		if p["until"] == "install":
			for i, ref in enumerate(refs):
				add(inst0 + i * O["install_step"], "install", "install", 8, ref=ref, status="In Progress")
				if i < n - 1:
					add(inst0 + i * O["install_step"] + 2, "install", "install", 15, ref=ref, status="Installed")
			return ev
		for i, ref in enumerate(refs):
			add(inst0 + i * O["install_step"], "install", "install", 8, ref=ref, status="In Progress")
			add(inst0 + i * O["install_step"] + 2, "install", "install", 15, ref=ref, status="Installed")
		t = inst0 + n * O["install_step"]
		add(t, "install", "snag", 10, ref=refs[0], text="Silicone finish uneven at the external perimeter joint", severity="Minor")
		add(t, "install", "snag", 11, ref=refs[-1], text="Handle alignment out on one sash, does not latch fully", severity="Major")
		if p["until"] == "snagging":
			add(t + 4, "install", "fix_snag", 9, index=0, text="Joint re-sealed and tooled")
			return ev
		add(t + 3, "install", "fix_snag", 9, index=0, text="Joint re-sealed and tooled")
		add(t + 3, "install", "fix_snag", 13, index=1, text="Striker plate adjusted, latch tested")
		add(t + 5, "pm", "close_snag", 10, index=0)
		add(t + 5, "pm", "close_snag", 11, index=1)
		add(t + 8, "install", "handover", 11)
		add(t + 8, "accounts", "pay", 16, share=None)
		if p["until"] == "service":
			add(O["service"], "service", "service", 10)
			add(O["service"] + 2, "service", "service_visit", 9)
			add(O["service"] + 5, "service", "service_done", 15)
		return ev


DEMO_MAIL_DOMAIN = "@example.com"


def discard_queued_mail():
	"""Delete the mails the demo documents queued for the demo users (Material Request received, assignments and so on).

	Muting emails only stops them being sent while the flag is set; the mails stay queued and the scheduler sends them afterwards, or fails
	with 'setup default outgoing Email Account'. Only unsent mail addressed to the demo users is removed. Returns the number removed."""
	cond = "eq.status in ('Not Sent', 'Error', 'Sending', 'Partially Sent')"
	values = {"domain": "%" + DEMO_MAIL_DOMAIN}
	names = frappe.db.sql_list(
		f"""select eq.name from `tabEmail Queue` eq where {cond}
			and not exists (select 1 from `tabEmail Queue Recipient` r where r.parent = eq.name and r.recipient not like %(domain)s)
			and exists (select 1 from `tabEmail Queue Recipient` r where r.parent = eq.name)""", values)
	if names:
		frappe.db.delete("Email Queue Recipient", {"parent": ["in", names]})
		frappe.db.delete("Email Queue", {"name": ["in", names]})
	return len(names)


def _console_progress(done, total, day, info=None):
	"""The counter for a load started from the command line: one line that updates in place."""
	import sys

	info = info or {}
	width = 30
	filled = int(width * done / max(total, 1))
	line = f"\r[{'#' * filled}{'.' * (width - filled)}] {done}/{total} {int(100 * done / max(total, 1)):3d}%  {day}  {info.get('project', '')} {info.get('step', '')}".ljust(110)
	sys.stdout.write(line + ("\n" if done >= total - 1 else ""))
	sys.stdout.flush()


def load_demo(only=None, progress=None):
	if progress is None:
		progress = _console_progress
	frappe.flags.mute_emails = True
	frappe.flags.in_demo_load = True
	if frappe.db.exists("NXG Enquiry", {"project_name": D.PROJECTS["P1"]["name"]}):
		print("The demo data is already loaded.")
		return
	frappe.set_user("Administrator")
	from .remover import remove_leftover_projects

	left = remove_leftover_projects()  # projects an earlier load or removal left behind would clash with the new ones by name
	if left:
		print(f"Removed {left} leftover demo project(s) from an earlier load.")
	first = dt.datetime(2026, 1, 2, 9, 0)
	r = Runner()
	with simulated_clock(first):
		_prepare(first)
		r = Runner()
		events = []
		for pkey, p in D.PROJECTS.items():
			if only and pkey not in only.split(","):
				continue
			events.extend(r.events(pkey, p))
		events.sort(key=lambda e: e[0])
		events = [e for e in events if e[0] <= dt.datetime(2026, 12, 7, 18, 0)]
		total = len(events)
		for done, (when, pkey, user, fn, kw) in enumerate(events):
			if progress:
				progress(done, total, when.date().isoformat(), {"project": pkey, "project_name": D.PROJECTS[pkey]["name"], "step": fn.replace("_", " ").capitalize(), "user": user})
			set_time(when)
			frappe.set_user(r.users[user])
			try:
				getattr(r, fn)(pkey, D.PROJECTS[pkey], **kw)
				discard_queued_mail()
				frappe.db.commit()
			except Exception:
				frappe.db.rollback()
				if fn.startswith("revision_"):
					# the revision examples are an extra; a failure there must not stop the rest of the demo
					import traceback

					print(f"SKIPPED {when} {pkey} {user} {fn}: {traceback.format_exc().splitlines()[-1]}")
					continue
				print(f"FAILED {when} {pkey} {user} {fn} {kw}")
				raise
		frappe.set_user("Administrator")
	frappe.flags.mute_emails = False
	print("Demo data loaded.")
	return r.state


def _prepare(first):
	M.setup_selling_price_list()
	M.setup_fiscal_year()
	M.setup_company_details()
	M.setup_users()
	items = M.setup_items()
	M.setup_suppliers()
	M.setup_customers()
	lk = M.setup_engineering(items)
	M.setup_quality_and_warranty(lk["systems"])
	M.setup_settings(items)
	M.setup_cost_sheet(lk, "2026-01-01")
	M.setup_opening_stock("2026-01-02", items)
	frappe.db.commit()


CACHE_KEY = "nxg_demo_load"
STALE_AFTER = 600  # seconds without a progress report
COMPANY_HELP = "Create the company in the setup wizard first: name Gulf Glass and Aluminium LLC, abbreviation GGA, country United Arab Emirates, currency AED."


def status():
	"""State of the desk-started load: idle, running, done or failed, with a message and whether the data is present."""
	info = frappe.cache.get_value(CACHE_KEY) or {}
	loaded = bool(frappe.db.exists("NXG Enquiry", {"project_name": D.PROJECTS["P1"]["name"]}))
	state = info.get("state") or ("done" if loaded else "idle")
	import time

	if state == "running" and info.get("updated") and time.time() - info["updated"] > STALE_AFTER:
		# a job that died with its worker never reports again; do not leave the site looking busy for ever
		info = {**info, "state": "failed", "message": "The background job stopped responding. Remove the demo data and start again; run it from the command line to see the error."}
		state = "failed"
	extra = {k: v for k, v in info.items() if k not in ("state", "message", "percent")}
	return {"state": state, "message": info.get("message", ""), "percent": info.get("percent", 0), "loaded": loaded, **extra}


def check_ready():
	"""Why the demo cannot be loaded here, or an empty string."""
	if not frappe.db.exists("Company", D.COMPANY["name"]):
		return COMPANY_HELP
	if frappe.db.get_value("Company", D.COMPANY["name"], "default_currency") != "AED":
		return "The demo company must use AED. " + COMPANY_HELP
	if status()["loaded"]:
		return "The demo data is already loaded on this site."
	if status()["state"] == "running":
		return "The demo data is already being loaded."
	return ""


def _push(user, state, message, percent=0, **extra):
	"""Store and publish the state of a desk-started job: the counter on the settings form reads it."""
	import time

	payload = {"state": state, "message": message, "percent": percent, "updated": time.time(), **extra}
	frappe.cache.set_value(CACHE_KEY, payload, expires_in_sec=7 * 24 * 3600)
	frappe.publish_realtime("nxg_demo_load", payload, user=user)


def run_job(user):
	"""Background job started from the Aluworks Settings button."""
	import time

	started = time.time()
	last = {}
	recent = []

	def progress(done, total, day, info=None):
		info = info or {}
		label = f"{info.get('project', '')} {info.get('step', '')}".strip()
		if label and (not recent or recent[-1] != label):
			recent.append(label)
			del recent[:-8]
		last.update(done=done, total=total, day=day, **info)
		elapsed = int(time.time() - started)
		eta = int(elapsed / done * (total - done)) if done >= 10 else None
		_push(user, "running", f"Loading demo data, {day} ({done} of {total} steps)", int(100 * done / max(total, 1)),
			  done=done, total=total, day=day, project=info.get("project"), project_name=info.get("project_name"), step=info.get("step"),
			  actor=info.get("user"), elapsed=elapsed, eta=eta, recent=list(recent))

	_push(user, "running", "Starting", 0, done=0, total=0, elapsed=0, recent=[])
	try:
		load_demo(progress=progress)
		frappe.db.commit()
		_push(user, "done", "The demo data is loaded. Sign-in details are in docs/DEMO_DATA.md.", 100, done=last.get("total", 0), total=last.get("total", 0),
			  elapsed=int(time.time() - started), recent=list(recent))
	except Exception as exc:
		frappe.db.rollback()
		frappe.log_error(title="thinkNXG Aluworks demo load failed")
		where = f" at step {last.get('done', 0) + 1} of {last.get('total', 0)} ({last.get('project', '')} {last.get('step', '')}, {last.get('day', '')})" if last else ""
		_push(user, "failed", f"The demo load stopped{where}: {frappe.utils.strip_html(str(exc))[:300]}", int(100 * last.get("done", 0) / max(last.get("total", 1), 1)),
			  done=last.get("done", 0), total=last.get("total", 0), project=last.get("project"), project_name=last.get("project_name"), step=last.get("step"),
			  day=last.get("day"), elapsed=int(time.time() - started), recent=list(recent), failed=True)
	finally:
		frappe.flags.mute_emails = False


def run_remove_job(user):
	"""Background job started from the Remove Demo Data button."""
	from .remover import remove_demo

	def set_state(state, message, percent=0):
		frappe.cache.set_value(CACHE_KEY, {"state": state, "message": message, "percent": percent}, expires_in_sec=7 * 24 * 3600)
		frappe.publish_realtime("nxg_demo_load", {"state": state, "message": message, "percent": percent}, user=user)

	def progress(done, total, label):
		_push(user, "running", f"Removing demo data: {label} ({done} of {total})", int(100 * done / max(total, 1)), done=done, total=total, step=label, removing=True)

	set_state("running", "Starting the removal", 0)
	try:
		problems = remove_demo(progress)
		if problems:
			_push(user, "failed", "The removal finished with problems: " + "; ".join(problems[:3]) + (f" (and {len(problems) - 3} more, see the Error Log)" if len(problems) > 3 else ""), 100, removing=True, done=1, total=1, recent=[], failed=True)
		else:
			frappe.cache.delete_value(CACHE_KEY)
			frappe.publish_realtime("nxg_demo_load", {"state": "removed", "message": "The demo data has been removed.", "percent": 100}, user=user)
	except Exception as exc:
		frappe.db.rollback()
		frappe.log_error(title="thinkNXG Aluworks demo removal failed")
		set_state("failed", f"The removal stopped: {frappe.utils.strip_html(str(exc))[:300]}", 0)
	finally:
		frappe.flags.mute_emails = False
		frappe.flags.in_demo_remove = False
