"""Checks the loaded demo data: totals reconcile, links resolve, the lifecycle is complete where it should be.

	bench --site <site> execute thinknxg_aluworks.demo.validate.run
"""

import frappe
from frappe.utils import flt


def run():
	fails, notes = [], []

	def check(ok, msg):
		(notes if ok else fails).append(("PASS " if ok else "FAIL ") + msg)

	def near(a, b, tol=0.02):
		return abs(flt(a) - flt(b)) <= tol

	# quotations: lines, discount, 5% VAT and grand total reconcile
	for q in frappe.get_all("NXG Quotation", fields=["name", "status", "total_list", "line_discount_total", "net_total", "additional_discount_amount", "total_after_discount", "tax_total", "grand_total", "erp_quotation", "erp_grand_total", "sales_order"]):
		lines = frappe.get_all("NXG Quotation Item", {"parent": q.name}, ["quantity", "list_rate", "amount", "net_after_discount", "vat_amount", "amount_with_vat"])
		check(near(sum(flt(l.amount) for l in lines), q.net_total, 0.05), f"{q.name}: lines add up to net total {q.net_total:,.2f}")
		check(near(q.net_total - q.additional_discount_amount, q.total_after_discount), f"{q.name}: net less discount = total after discount")
		check(near(q.total_after_discount * 0.05, q.tax_total, 0.05), f"{q.name}: VAT {q.tax_total:,.2f} is 5% of {q.total_after_discount:,.2f}")
		check(near(q.total_after_discount + q.tax_total, q.grand_total, 0.02), f"{q.name}: grand total {q.grand_total:,.2f} = after discount + VAT")
		check(near(sum(flt(l.vat_amount) for l in lines), q.tax_total, 0.05), f"{q.name}: line VAT adds up to total VAT")
		if q.erp_quotation:
			check(near(q.erp_grand_total, q.grand_total, 0.15), f"{q.name}: ERP quotation total matches ({q.erp_grand_total:,.2f})")
		if q.sales_order:
			so = frappe.db.get_value("Sales Order", q.sales_order, ["grand_total", "total_taxes_and_charges", "docstatus", "currency"], as_dict=True)
			check(near(so.grand_total, q.grand_total, 0.15) and so.docstatus == 1 and so.currency == "AED", f"{q.name}: Sales Order {q.sales_order} submitted, AED {so.grand_total:,.2f}")
	# invoices and payments
	for si in frappe.get_all("Sales Invoice", {"docstatus": 1}, ["name", "grand_total", "total_taxes_and_charges", "net_total", "outstanding_amount", "currency", "rounded_total"]):
		check(near(si.net_total * 0.05, si.total_taxes_and_charges, 0.05), f"{si.name}: VAT is 5% of net {si.net_total:,.2f}")
		paid = flt(frappe.db.sql("select sum(allocated_amount) from `tabPayment Entry Reference` where reference_name=%s and docstatus=1", si.name)[0][0])
		check(near(si.rounded_total - paid, si.outstanding_amount, 0.05), f"{si.name}: outstanding {si.outstanding_amount:,.2f} after payments {paid:,.2f}")
	# ledgers balance
	d, c = frappe.db.sql("select sum(debit), sum(credit) from `tabGL Entry` where is_cancelled=0")[0]
	check(near(d, c, 0.5), f"General ledger balances ({flt(d):,.2f} debit, {flt(c):,.2f} credit)")
	neg = frappe.db.sql("select count(*) from `tabBin` where actual_qty < -0.0001")[0][0]
	check(neg == 0, "No item has negative stock")
	# links
	for dt, field, target in (("NXG Production Order", "sales_order", "Sales Order"), ("NXG Dispatch Note", "sales_order", "Sales Order"), ("NXG Installation Job", "sales_order", "Sales Order"), ("NXG Warranty", "installation_job", "NXG Installation Job"), ("NXG Service Request", "warranty", "NXG Warranty")):
		rows = frappe.get_all(dt, pluck=field)
		bad = [r for r in rows if r and not frappe.db.exists(target, r)]
		check(not bad, f"{dt}: all {len(rows)} references to {target} resolve")
	# lifecycle shape
	def count(dt, **f):
		return frappe.db.count(dt, f)

	check(count("NXG Enquiry") == 10, f"10 enquiries ({count('NXG Enquiry')})")
	check(count("NXG Enquiry", status="Won") == 5, f"5 enquiries won ({count('NXG Enquiry', status='Won')})")
	check(count("NXG Enquiry", status="Lost") == 1, "1 enquiry lost")
	check(count("NXG Quotation", status="Pending Approval") == 1, "1 quotation waiting for approval")
	check(count("NXG Warranty", status="Active") > 0, f"{count('NXG Warranty')} warranties issued")
	check(count("NXG Service Request") >= 1, "service request recorded")
	check(count("NXG Snag", status="Open") >= 1, "an open snag exists for the snagging demo")
	check(count("NXG QC Inspection", status="Failed") >= 1 and count("NXG QC Inspection", status="Passed") > 10, "QC has both failed and passed inspections")
	check(count("NXG Project Revision", status="Approved") >= 1, "a Project Revision is approved")
	check(count("NXG BOQ Revision Request", status="Applied") >= 1, "a BOQ revision is applied")
	check(count("NXG Budget Revision Request", status="Applied") >= 1, "a budget revision is applied")
	check(count("NXG BOQ Revision Request", status="Pending Approval") >= 1, "a BOQ revision is waiting for approval")
	check(frappe.db.count("GL Entry", {"is_cancelled": 0, "project_revision": ["is", "set"]}) > 0, "ledger entries are tagged with a Project Revision")
	check(frappe.db.count("GL Entry", {"is_cancelled": 0, "budget_head": "Labour"}) > 0, "ledger entries are tagged with the Labour budget head")
	for b in frappe.get_all("NXG Project Budget", {"revision_no": [">", 0], "status": "Approved"}, ["name", "total_budget", "revision_no"]):
		first = frappe.get_all("NXG Budget Revision", {"parent": b.name}, ["total_before"], order_by="revision_no asc", limit=1)
		check(first and flt(b.total_budget) > flt(first[0].total_before), f"{b.name}: revised budget {flt(b.total_budget):,.2f} is above the original {flt(first[0].total_before if first else 0):,.2f}")
	check(frappe.db.count("NXG Configuration Component", {"qty_edited": 1}) > 0, "a typed component quantity is kept on an approved configuration")
	check(frappe.db.count("NXG Estimate Rate Override", {"rate_for": "Profile Technology"}) > 0, "an estimate carries its own technology rate")
	own = frappe.get_all("NXG Estimate Opening Rate", filters={"individual": 1, "parenttype": "NXG Estimate"},
						 fields=["labour_quantity", "labour_per_opening", "labour_rate", "transport_quantity", "transport_per_opening", "transport_amount"])
	check(len(own) >= 2 and all(abs(r.labour_rate - r.labour_quantity * r.labour_per_opening) < 0.01 and abs(r.transport_amount - r.transport_quantity * r.transport_per_opening) < 0.01 for r in own),
		  "estimate openings carry their own labour and transport rates, each quantity x rate")
	check(frappe.db.count("NXG Cost Sheet Rate", {"rate_for": "Profile Technology"}) > 0, "the cost sheet has a technology rate")
	pos = frappe.get_all("Purchase Order", {"docstatus": 1}, ["name", "nxg_boq", "nxg_requirement"])
	check(pos and all(po.nxg_boq or po.nxg_requirement for po in pos), f"all {len(pos)} purchase orders carry the BOQ or requirement they were raised for")
	for t in ("NXG Cutting Plan", "NXG Material Requirement", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Delivery Note", "Sales Invoice", "Payment Entry"):
		check(count(t) > 0, f"{t}: {count(t)} records")
	print("\n".join(notes[-12:]))
	print(f"\n{len(notes)} checks passed, {len(fails)} failed")
	for f in fails:
		print(f)
	return not fails
