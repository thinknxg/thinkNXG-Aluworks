# thinkNXG Aluworks - Phase 5 (Quotation and Sales Conversion)

*Delivered as `thinknxg_aluworks` 0.5.1 (0.5.0 plus your two changes: Lead/Prospect handling, and VAT on the quotation). Phase 6 is not started and waits for your approval of this phase.*

## 0. Status, decisions and assumptions

**Verified.** `tools/validate_app.py`: 3,106 checks against `frappe` and `erpnext` `version-16`, 0 failures. Every thinkNXG ERP field this phase reads or writes on Quotation, Quotation Item, Sales Order, Item, Price List, Lead, Prospect, Prospect Lead, Customer and the tax template was checked against the v16 source. 163 framework-free unit tests pass (17 new: 10 for VAT, 7 for the Lead/Prospect rules). The customer print was rendered with Jinja against a stand-in document, with and without discounts.

**Not yet run.** Nothing here has run on a bench or in a browser. There are 139 integration tests in the app (20 new this patch: 13 for Leads and Prospects, 6 net for quotations, 1 install check), and none has run. Neither have the creation of the Lead, Prospect, thinkNXG ERP Quotation, Customer and Sales Order, the custom fields, the Lead hook, the form scripts, the register report or the print. Run section 10 first and treat any failure as a Phase 5 defect.

**What changed in 0.5.1 (your Q1 and Q6).**
- Every enquiry is made on its **own new Lead**, and every Lead is recorded in a **Prospect**: the Prospect with the same company name (ignoring case and spacing), else a new one. A Lead saved anywhere in thinkNXG ERP is recorded in a Prospect too. One switch in Aluworks Settings turns this off.
- A quotation goes to the enquiry's **Customer** when it has one, else to its **Prospect**. When the customer accepts, the Prospect becomes a Customer (once), and the Sales Order is made for it. The enquiry and later versions then point at the Customer.
- The quotation shows **net price with VAT** on every line (net rate, net rate incl. VAT, amount, VAT, amount incl. VAT) and in the totals (total before VAT, each VAT row, total incl. VAT). The same figures print for the customer.
- A defect from Phase 2 is fixed: the *Aluworks Enquiry* button on a Lead read a `source` field that Lead does not have (it is `utm_source`), which would have failed.

**Your decisions.** An `NXG Quotation` that creates an thinkNXG ERP Quotation; prices from the approved estimate with a discount per line and overall; approval only when a limit is passed; accepting creates an thinkNXG ERP Sales Order with one line per opening, linked to its approved configuration. Phase 4 assumptions on margin, overhead and master rates were confirmed as built.

**Assumptions I made (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| Q1 | **Your decision.** Saving an enquiry without a Lead creates a new Lead (name, company, contact, mobile, email, source and owner from the enquiry) and records it in a Prospect. A Lead can be used by one enquiry only. The *Aluworks Enquiry* button on a Lead is still allowed, for a Lead that has no enquiry yet. | Medium |
| Q1a | A Prospect is one company and is named after it. The match is on the cleaned, case-insensitive company name; for an enquiry of an existing Customer, the Customer's own Prospect is used when it has one. Several enquiries of one company therefore share one Prospect and keep a Lead each. | Medium |
| Q1b | **Existing Customer:** the enquiry still gets its own new Lead and the Customer's Prospect (created if missing), as you chose. The quotation goes to the Customer. | Low |
| Q1c | If another Lead already has the enquiry's email, thinkNXG ERP refuses a second one (unless CRM Settings allow duplicates). The new Lead is then created **without the email**, with a notice; the email stays on the enquiry. | Low |
| Q1d | **On acceptance** the Prospect is converted to a Customer by this app's own code, copying what thinkNXG ERP's conversion does (name, Company type, customer group and territory from the Prospect or Selling Settings, `prospect_name`, and `lead_name` when the Prospect has one Lead or this enquiry's Lead is free), so a Sales Executive without Customer rights can accept. thinkNXG ERP then copies the Lead and Prospect contacts and addresses. If a Customer of the same name already exists but is not linked, conversion stops with a message; choose that Customer on the enquiry. | Medium |
| Q1e | Enquiries saved before 0.5.1 get their Lead and Prospect the next time they are saved, or when they are first quoted. Nothing is back-filled in bulk. | Low |
| Q2 | List rate per opening = the estimate's **selling price per unit**. Quantity comes from the estimate. You cannot edit price or quantity on the quotation, only discounts; to change them, change the estimate and re-quote. | Medium |
| Q3 | **Overall discount** is a percentage of the net total after line discounts and maps to thinkNXG ERP's Additional Discount on Net Total. | Low |
| Q4 | Approval is needed when the total discount or any line discount is above *Max Discount Without Approval %* (default 5), when the margin of the net price is below *Min Margin Without Approval %* (default 10), or when the price is below cost. Margin here is measured on the price charged. Both limits are in Aluworks Settings. | Medium - check the defaults |
| Q5 | The approver is the Sales Manager, the Administrator or a System Manager. The Sales Executive sees *why* approval is needed in words, never the cost or margin figures. | Low |
| Q6 | **Your decision.** The quotation shows **net price with VAT**: per line (net rate, net rate incl. VAT, amount, VAT, amount incl. VAT) and in the totals. VAT is worked out here from the Sales Taxes and Charges Template (the one chosen on the quotation, else the company default) and applied to the total after the overall discount, as thinkNXG ERP does. | Medium |
| Q6a | Supported rows: On Net Total, On Previous Row Amount, On Previous Row Total, On Item Quantity, Actual. A template with *Included in Print Rate* is **refused**, because estimate prices are net and tax must be added on top. | Medium - tell me if your VAT template is tax-inclusive |
| Q6b | Each line carries its share of the overall discount, then its share of the VAT, rounded so the lines add up to the total VAT to the last baisa. Quantities are whole units. | Low |
| Q6c | When the thinkNXG ERP Quotation is created, its VAT is compared with ours. A difference above 0.01 shows a red message and the thinkNXG ERP grand total is kept on the form; it does not block issuing. | Low |
| Q7 | Every opening is one line of the generic non-stock item `NXG-OPENING`, with the opening's description on the line. The item is created on first use. | Low |
| Q8 | The thinkNXG ERP Quotation is created and **submitted** when you issue. It is **cancelled** when the version is superseded or rejected. Expiry (daily job) marks only the NXG Quotation Expired; thinkNXG ERP marks its own Quotation expired by itself. | Low |
| Q9 | Accepting creates a **draft** Sales Order (not submitted), so that sales administration can review it and submit it. Its delivery date is the one you enter on acceptance. | Medium |
| Q10 | Rejecting moves the enquiry back to *Negotiation*, not *Lost*, because a revised version usually follows. Mark it Lost yourself if not. Accepting moves the enquiry to *Won*. | Low |
| Q11 | The estimate, its configurations and the openings are already locked by their own approvals; this phase adds no further lock. Issuing refuses a quotation whose estimate has been superseded. | Low |
| Q12 | The thinkNXG ERP Quotation uses the first enabled **selling Price List in the company currency**; if none exists, issuing says so. | Low |
| Q13 | The Sales Order is created with thinkNXG ERP's own mapper `_make_sales_order` (a private function in `erpnext.selling.doctype.quotation.quotation`) so that Sales Executives, who hold no thinkNXG ERP sales role, can accept; permissions are checked on the NXG Quotation instead. | Medium - an thinkNXG ERP upgrade could rename it |

## 1. Business requirements

- Turn an approved estimate into a customer quotation with discounts, tax, payment terms and conditions.
- Control discounts and margin without showing cost to the sales team.
- Keep history: revisions are versions; the latest issued one is the one in force.
- Carry the opening and its approved configuration from quotation to Sales Order, so production can trace each line.

## 2. Functional specification

```mermaid
flowchart LR
  EST[Approved Estimate] --> NQ[NXG Quotation]
  ENQ[Enquiry with Customer or Prospect] --> NQ
  NQ -->|issue| EQ[thinkNXG ERP Quotation, submitted]
  EQ -->|customer accepted| SO[thinkNXG ERP Sales Order, draft]
  NQ -->|rejected or superseded| X[thinkNXG ERP Quotation cancelled]
```

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Pending_Approval: request approval, limit passed
  Pending_Approval --> Approved: Sales Manager approves
  Draft --> Issued: within limits
  Approved --> Issued: issue
  Approved --> Draft: edited
  Pending_Approval --> Draft: edited
  Issued --> Accepted: customer accepted
  Issued --> Rejected: customer rejected
  Issued --> Expired: valid till passed
  Issued --> Superseded: newer version issued
```

**Pricing.** Net rate = list rate x (1 - line discount %); line amount = net rate x quantity; net total = sum; overall discount = net total x overall %; total before VAT = net total - overall discount. Total discount % is against the list total. VAT is then worked out on the total before VAT from the tax template; the total incl. VAT is their sum.

```mermaid
flowchart LR
  ENQ[Enquiry saved] --> L[New Lead]
  L --> P{Prospect with the same company name?}
  P -->|yes| PP[Lead added to it]
  P -->|no| PN[New Prospect with the Lead]
  PP --> Q[Quotation to the Prospect]
  PN --> Q
  C[Existing Customer] --> Q2[Quotation to the Customer]
  Q -->|accepted| CU[Prospect becomes a Customer]
  CU --> SO[Sales Order]
  Q2 -->|accepted| SO
```

**Issue.** Creates and submits the thinkNXG ERP Quotation (one line per opening, item `NXG-OPENING`, the discount as thinkNXG ERP's line discount, the overall discount as its additional discount, the tax template, payment terms and conditions), sets *Active Quotation* and status *Quoted* on the enquiry, and supersedes any earlier issued version of the enquiry.

**Accept.** Asks for the delivery date. For a quotation to a Prospect, creates the Customer first. Then creates the draft Sales Order by thinkNXG ERP's own Quotation-to-Sales-Order mapping, with each line carrying its opening and configuration, and sets the enquiry to Won with the Customer.

## 3. Data model

| DocType | Purpose |
|---|---|
| NXG Quotation | Versioned quotation of an enquiry |
| NXG Quotation Item | One opening: list rate, discount, net rate, amount, VAT, net rate and amount incl. VAT; unit cost and margin at permission level 1 |
| NXG Quotation Tax | New: one VAT or charge row (description, rate, amount, running total), worked out from the template |
| Custom fields (not core changes) | `nxg_quotation`, `nxg_enquiry` on Quotation and Sales Order; `nxg_project_opening`, `nxg_configuration` on their item tables |
| NXG Aluworks Settings | New: quotation validity days, max discount %, min margin %, *Auto-create Leads and Prospects* |
| NXG Enquiry | New read-only *Active Quotation* and *Prospect* links; *Lead* is created automatically |
| NXG Quotation | New: *Quotation To* (Customer or Prospect) and *Quoted To* (dynamic link), VAT total, total incl. VAT, thinkNXG ERP grand total |

New module **Aluworks Quotation**; pure rules in `thinknxg_aluworks/quotation/pricing.py` (prices), `quotation/vat.py` (VAT) and `prospecting/rules.py` (Lead and Prospect matching).

## 4. Backend

| File | Role |
|---|---|
| `quotation/pricing.py` | Framework-free pricing, approval rules, re-reading the estimate |
| `quotation/vat.py` | Framework-free VAT from the template rows, line shares that add up exactly |
| `prospecting/rules.py` | Framework-free Lead values, Prospect name matching, duplicate-email rule |
| `prospecting/service.py` | Creates the Lead, finds or creates the Prospect, converts a Prospect to a Customer; the `Lead on_update` hook |
| `quotation/service.py` | Reads the estimate and the tax template, creates the item, the thinkNXG ERP Quotation and the Sales Order |
| `quotation/expiry.py` | Daily job that expires issued quotations past their date |
| `setup/custom_fields.py` | Creates the custom fields on install and migrate |
| `aluworks_quotation/doctype/nxg_quotation/nxg_quotation.py` | Validation, repricing on every save, approval flow, issue, accept, reject |

## 5. API (whitelisted, `api/quotation.py`)

| Function | Who | Does |
|---|---|---|
| `create_quotation(enquiry)` | create on Quotation | Returns the enquiry and its approved estimate for a new quotation |
| `request_approval(quotation)` | write on the quotation | Draft to Pending Approval (only when approval is needed) |
| `approve_quotation(quotation)` | Sales Manager, Administrator, System Manager | Pending Approval to Approved |
| `issue_quotation(quotation)` | write on the quotation | Creates the thinkNXG ERP Quotation, status Issued |
| `accept_quotation(quotation, delivery_date)` | write on the quotation | Creates the draft Sales Order, status Accepted |
| `reject_quotation(quotation, reason, remarks)` | write on the quotation | Cancels the thinkNXG ERP Quotation, status Rejected |
| `new_version(quotation)` | create on Quotation | Unsaved copy as the next version |

## 6. Validations

Customer on the enquiry; estimate belongs to the enquiry and is Approved; discounts 0 to 100; valid-till not before the quotation date; locked once Issued, Accepted, Rejected, Expired or Superseded; a quotation over the limits cannot be issued unless approved; issuing and accepting refuse an expired quotation; acceptance needs a delivery date.

## 7. Workflow

Draft, Pending Approval, Approved, Issued, then Accepted, Rejected, Expired or Superseded (section 2). Editing an approved quotation returns it to Draft and clears the approval.

## 8. Permissions

| Role | NXG Quotation |
|---|---|
| thinkNXG Administrator, System Manager | full |
| Sales Manager | full, approves, sees cost and margin |
| Sales Executive | create and edit, **no** cost or margin |
| Estimation Engineer, Project Manager | read |
| Costing Manager, Management User, Accounts User | read, see cost and margin |

thinkNXG ERP Quotation and Sales Order are created by the system on the user's behalf after these checks, so nobody needs an thinkNXG ERP sales role for this flow.

## 9. External integration flags

No CAD, CNC or machine integration. **E-invoicing and VAT filing are not part of this phase** (Phase 9); the VAT shown here is the quotation's, not a tax invoice. A selling Price List in the company currency and a tax-exclusive Sales Taxes and Charges Template (VAT) must exist in thinkNXG ERP. The Lead and Prospect handling uses only thinkNXG ERP's own CRM doctypes; nothing external. The mapping uses the private function `_make_sales_order`; re-check it after an thinkNXG ERP upgrade.

## 10. Installation and first-run checklist

```bash
cd ~/frappe-bench
bench get-app /path/to/thinknxg_aluworks
bench --site your.site migrate                  # creates the custom fields and the daily job
bench --site your.site clear-cache && bench build --app thinknxg_aluworks
bench --site your.site run-tests --app thinknxg_aluworks
```

1. Aluworks Settings: check *Quotation Limits* (validity 30 days, max discount 5%, min margin 10%).
2. thinkNXG ERP: confirm a selling Price List in your company currency and a default VAT template for the company.
3. Save a new enquiry for a company that is not in thinkNXG ERP: check that a Lead and a Prospect (named after the company) were created and linked (*View > Lead*, *View > Prospect*). Save a second enquiry for the same company: it has a new Lead in the same Prospect. Save one for an existing Customer: new Lead, the Customer's Prospect.
3a. Take an enquiry with an approved estimate. *Create > Quotation*: lines, quantities and list rates come from the estimate; *Quoted To* is the Prospect (or the Customer).
3b. Check the VAT: each line shows VAT and the amount incl. VAT, the totals show total before VAT, VAT and total incl. VAT. Compare with a hand calculation at 5%.
4. Give one line a 3% discount and save: totals update; *Within the discount and margin limits* shows.
5. Set an overall discount of 20%: the form says approval is needed and why, without figures. **Request Approval**, then as a Sales Manager **Approve**.
6. **Issue to Customer**: status Issued, an thinkNXG ERP Quotation is linked, the enquiry shows Quoted and its Active Quotation. Open the thinkNXG ERP Quotation: it is addressed to the Prospect (or Customer), one line per opening, the discounts and the VAT lines are there, and its grand total equals *thinkNXG ERP Grand Total* and *Total incl. VAT* on the form.
7. Make a **New Version**, change a discount, issue it: the first becomes Superseded and its thinkNXG ERP Quotation is cancelled.
8. **Customer Accepted**: enter a delivery date; for a Prospect, a Customer is created and linked to the Prospect and Lead; a draft Sales Order appears for that Customer with the opening and configuration on each line; the enquiry is Won and shows the Customer. A new version of the quotation now goes to the Customer.
9. On another enquiry, **Customer Rejected**: the thinkNXG ERP Quotation is cancelled and the enquiry returns to Negotiation.
10. As a Sales Executive: no cost or margin fields are visible. Print *NXG Quotation*: net price with VAT, no cost, no margin. Run the *Quotation Register* report.
11. Aluworks Settings: switch *Auto-create Leads and Prospects* off, save an enquiry: no Lead or Prospect is made. Switch it on again.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Prices come from the approved estimate and cannot drift | `test_priced_from_the_approved_estimate`, `test_estimate_must_be_the_approved_one` |
| 2 | Line and overall discounts compute and round correctly | `test_line_and_totals`, `test_overall_discount_is_on_net_total`, `test_rounding_to_three_places` |
| 3 | Limits require approval; reasons show no cost figures | `TestPricing` approval tests, `test_discounts_are_applied_and_checked_against_limits` |
| 4 | An over-limit quotation cannot be issued unapproved | `test_over_limit_needs_approval_before_issue` |
| 5 | Editing after approval reopens the draft | `test_editing_after_approval_returns_to_draft` |
| 6 | Issuing creates a submitted thinkNXG ERP Quotation with the right lines | `test_issue_creates_the_erpnext_quotation` |
| 7 | A newer version supersedes the older and cancels its thinkNXG ERP Quotation | `test_new_version_supersedes_the_issued_one` |
| 8 | Acceptance creates a draft Sales Order, one line per opening, linked | `test_accept_creates_a_draft_sales_order_per_opening` |
| 9 | Rejection and expiry close the quotation | `test_reject_cancels_the_erpnext_quotation`, `test_expired_quotations_are_closed_by_the_daily_job` |
| 10 | Sales Executives cannot see cost | `test_sales_executive_cannot_see_cost`, `test_register_report_and_costs_hidden_field_levels` |
| 11 | Every enquiry has its own new Lead, in a Prospect shared by the same company | `test_new_enquiry_gets_its_own_lead_and_a_prospect`, `test_second_enquiry_of_the_same_company_has_a_new_lead_in_the_same_prospect`, `test_a_lead_cannot_be_shared_by_two_enquiries` |
| 12 | Existing Customers and any saved Lead are covered; the switch works | `test_enquiry_for_an_existing_customer_still_gets_a_lead_and_prospect`, `test_any_lead_saved_is_recorded_in_a_prospect`, `test_switching_the_automation_off` |
| 13 | A quotation goes to the Customer or the Prospect; accepting a Prospect quotation creates the Customer and the order | `test_enquiry_without_a_customer_is_quoted_to_its_prospect`, `test_prospect_quotation_is_issued_and_accepting_creates_the_customer`, `test_a_later_version_goes_to_the_new_customer` |
| 14 | VAT per line and in total, lines add up, and it matches thinkNXG ERP | `TestVat`, `test_vat_is_shown_per_line_and_in_total_and_matches_erpnext`, `test_a_template_that_includes_tax_in_the_price_is_refused` |

## 12. Tests

| Layer | Count |
|---|---|
| Framework-free unit tests (all phases) | 163 |
| Browser-model parity cases (node) | 12 move cases and 4 snap cases |
| Bench integration tests (all phases) | 139 |

## 13. What comes next

Open from before: your Sidebar/Dock export and the first-run results for Phases 1 to 4. Phase 6 starts only after you approve this phase.
