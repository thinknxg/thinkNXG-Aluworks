# thinkNXG Aluworks - Phase 4 (Estimation, BOQ and Costing)

*Delivered as `thinknxg_aluworks` 0.4.0. Phase 5 is not started and waits for your approval of this phase.*

## 0. Status, decisions and assumptions

**Verified.** `tools/validate_app.py`: 2,714 checks against `frappe` and `erpnext` `version-16`, 0 failures. 135 framework-free unit tests pass; 34 are new and cover cost sheet validation, every quantity rule, finishes, the cost build-up, bill-of-materials aggregation, currency conversion and a hand-calculated end-to-end estimate. Both print formats were rendered with Jinja against a stand-in document.

**Not yet run.** Nothing in this phase has run on a bench or in a browser: the 25 new integration tests (93 in total), the Currency Exchange look-up, the form scripts and the two reports and print formats inside the desk. Run section 10 first and treat any failure as a Phase 4 defect.

**Your decisions.** One versioned Estimate per Enquiry; profile quantity is cut length plus wastage %; cost is materials + fabrication + installation + overhead + margin, all set on the Cost Sheet per company; a Cost Sheet may be in any currency and the Estimate converts it to the company currency using the thinkNXG ERP exchange rate on the estimate date and stores the rate it used.

**Assumptions I made (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| P1 | **Margin is a markup on cost**: selling = cost x (1 + margin %). A 20% margin therefore gives a 16.7% share of the selling price; the estimate shows both. | Medium - changes every price |
| P2 | Overhead is charged on materials + fabrication + installation (not on glass or hardware separately). | Low |
| P3 | Profile wastage: the product system's *Default Wastage %* when it is above 0, otherwise the technology default in Aluworks Settings. Glass wastage is on the Cost Sheet. Hardware and accessories have no wastage. | Low |
| P4 | A profile is priced **per metre** or **per kg** (weight per metre x gross length). A per-kg rate on a profile with no weight is an unpriced line, never a zero. | Low |
| P5 | The finish is charged on the **gross** length (or weight) of every profile of a configuration that has a finish, **except** gaskets and reinforcement, and except profiles whose master already carries its own finish. *Mill Finish* needs no rate. | Medium |
| P6 | Fabrication and installation are charged per m2 and per opening, per technology, with a row for *All* as the fallback. The area is the opening width x height. | Medium |
| P7 | A missing rate (material, finish or conversion) or an opening without an approved configuration makes a line **unpriced**: it costs nothing, is listed in the warnings, keeps the estimate in **Draft** and blocks approval. | Low |
| P8 | Only an opening's **Approved** configuration is estimated. Cancelled and on-hold openings are left out. | Low |
| P9 | Rates on a Cost Sheet are in the sheet's currency and are converted once with the estimate's rate; a rate you type on the estimate overrides the fetched one. | Low |
| P10 | The reference purchase rates on the masters carry no currency. *Add Missing Rates from Masters* assumes they are in the sheet's currency. | Medium - check them |
| P11 | An estimate is **not** thinkNXG-submittable: it is recalculated every time it is saved until it is approved. Cost Sheets **are** submittable, so the rates an approved estimate used cannot change. | Low |
| P12 | Money is rounded to 3 decimals (OMR); quantities to 3 decimals. | Low |
| P13 | No stock-bar optimisation: you pay for cut length + wastage, not whole bars. Bar nesting and offcuts arrive with cutting in Phase 7. | Medium |
| P14 | The BOQ print lists quantities and areas only. Prices appear on the quotation (Phase 5). | Low |

## 1. Business requirements

- Cost the enquiry from the approved configurations of its openings, in company currency, with a bill of materials the buyer can use.
- Keep purchase rates under control: only the Purchase Manager and the Administrator edit them; the Costing Manager sees them but cannot change them.
- Keep history: every estimate is a version; the approved one is the one the enquiry points to.
- Never hide a gap: anything that could not be priced is shown and stops approval.

## 2. Functional specification

```mermaid
flowchart LR
  CS[Cost Sheet submitted] --> E[Estimate]
  ENQ[Enquiry] --> E
  OPN[Project Openings] --> CFG[Approved Configurations]
  CFG --> E
  FX[Currency Exchange] --> E
  E --> BOM[Bill of Materials]
  E --> BOQ[BOQ per opening]
  E --> TOT[Totals and margin]
```

**Cost Sheet** (`NXG Cost Sheet`, submittable). One company, one rate currency, one valid-from date. Material rates for profiles (per metre or per kg), hardware (each), glass (per m2) and accessory items (each); finish rates (per kg or per metre); fabrication and installation per technology; overhead %, margin % and glass wastage %. A company may have several sheets over time; two submitted sheets with the same company, currency and valid-from date are refused.

**Estimate** (`NXG Estimate`). Created from the enquiry (*Create > Estimate*), which suggests the newest valid submitted sheet of the company. Saving recalculates the whole estimate from the current approved configurations. It lists each opening (size, quantity, cost and selling per unit and in total) and the bill of materials summed over all openings.

```mermaid
flowchart TD
  A[Opening: approved configuration] --> B[Components: profiles, glass, hardware, accessories]
  B --> C[Profile: cut length + wastage x rate]
  B --> D[Glass: area + wastage x rate]
  B --> F[Hardware and accessories: count x rate]
  C --> G[Finish on gross profile]
  C --> M[Material]
  D --> M
  F --> M
  G --> M
  M --> DIR[Direct = material + fabrication + installation]
  P[Fabrication and installation per m2 and per opening] --> DIR
  DIR --> OH[+ overhead %]
  OH --> COST[Cost]
  COST --> MG[+ margin % of cost]
  MG --> SELL[Selling]
```

**Approval.** Only a *Costed* estimate (every line priced) can be approved, by the Costing Manager, the Administrator or a System Manager. Approval is refused when the cost sheet is no longer submitted or when an opening's approved configuration has changed since the estimate was calculated (save it again to recalculate). Approving supersedes the earlier approved estimate and sets *Approved Estimate* on the enquiry.

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Costed: save, nothing unpriced
  Costed --> Draft: save, a rate is missing
  Costed --> Approved: approve
  Approved --> Superseded: a newer version is approved
  Approved --> [*]
```

## 3. Data model

| DocType | Kind | Purpose |
|---|---|---|
| NXG Cost Sheet | submittable | Rates for a company and currency from a date |
| NXG Cost Sheet Rate / Finish Rate / Process Rate | child | Material, finish and conversion rates |
| NXG Estimate | document | Versioned estimate of an enquiry |
| NXG Estimate Opening | child | One opening: size, quantity, unit and total cost |
| NXG Estimate Material | child | Bill of materials line: quantity, wastage, rate, amount, priced |
| NXG Enquiry | extended | New read-only *Approved Estimate* link |

New module **Aluworks Estimation** (`aluworks_estimation`); the pure engine is the package `thinknxg_aluworks/estimation/`.

## 4. Backend

| File | Role |
|---|---|
| `estimation/costing.py` | Framework-free engine: cost sheet checks, rate index with conversion, material lines, finish, cost build-up, BOM aggregation, totals |
| `estimation/service.py` | Loads openings, approved configurations, components (through `frappe.qb`) and masters; exchange rate; default cost sheet |
| `aluworks_estimation/doctype/nxg_estimate/nxg_estimate.py` | Validation, conversion rate, recalculation, staleness check, approval |
| `aluworks_estimation/doctype/nxg_cost_sheet/nxg_cost_sheet.py` | Validation, row descriptions, duplicate-sheet check on submit |

## 5. API (whitelisted, `api/estimation.py`)

| Function | Who | Does |
|---|---|---|
| `default_cost_sheet(company, estimate_date)` | read on Cost Sheet | Newest submitted valid sheet |
| `fetch_conversion_rate(cost_sheet, estimate_date)` | read on Cost Sheet | Exchange rate to company currency (0 when none) |
| `approve_estimate(estimate)` | Costing Manager, Administrator, System Manager | Approve |
| `new_version(estimate)` | create on Estimate | Unsaved copy as the next version |
| `fill_missing_rates(cost_sheet)` | Purchase Manager, Administrator, System Manager | Add rows from the masters' reference rates (draft sheets only) |

## 6. Validations

- Cost sheet: company, currency and date required; one reference per rate row; basis must suit the kind; rate above zero; no duplicate rows; one conversion row per technology; percentages in range; at least one rate to submit; no duplicate submitted sheet.
- Estimate: sheet submitted, same company, valid on the estimate date; conversion rate above zero (a missing exchange rate is an error that tells you what to add); enquiry must have active openings; locked once Approved or Superseded.

## 7. Workflow

Draft -> Costed -> Approved -> Superseded (section 2). Cost Sheets use the standard Draft, Submitted, Cancelled.

## 8. Permissions

| Role | Cost Sheet | Estimate |
|---|---|---|
| thinkNXG Administrator, System Manager | full, submit, cancel | full |
| Purchase Manager | create, edit, submit, cancel | read |
| Costing Manager | **read only** | create, edit, approve |
| Estimation Engineer | read | create, edit |
| Management User, Accounts User | read | read |
| Sales Manager | - | read |

Sales Executives do not see estimates. Costs appear only in Estimate, Cost Sheet, the two reports and the *NXG Estimate Sheet* print; the *NXG BOQ* print carries no money.

## 9. External integration flags

No CAD, CNC or machine integration in this phase. **Currency Exchange** records (thinkNXG ERP) are needed for any cost sheet whose currency differs from the company's; thinkNXG ERP may also fetch rates from an online provider if you have enabled that in your site settings, which is outside this app. Supplier price lists and thinkNXG ERP Item Price are *not* read: rates live on the Cost Sheet by design.

## 10. Installation and first-run checklist

```bash
cd ~/frappe-bench
bench get-app /path/to/thinknxg_aluworks        # or unzip into apps/
bench --site your.site install-app thinknxg_aluworks   # first install
bench --site your.site migrate                  # upgrade from 0.3.x
bench --site your.site clear-cache && bench build --app thinknxg_aluworks
bench --site your.site execute thinknxg_aluworks.setup.sample_data.load_sample_masters
bench --site your.site run-tests --app thinknxg_aluworks
```

1. Open *Aluworks Estimation*: Cost Sheets and Estimates are in the workspace, and *Estimates* and *Cost Sheets* shortcuts appear.
2. Open Cost Sheet *SAMPLE Rates* (submitted, created by the sample loader in your default company's currency).
3. Take an enquiry with an approved configuration (use the Phase 3 sample), choose *Create > Estimate*: the sheet, overhead and margin are filled.
4. Save: status **Costed**, totals, one row per opening, bill of materials with wastage. Change the opening quantity and save again: totals scale.
5. Make a draft cost sheet with one rate, submit it, estimate against it: the estimate is **Draft**, warnings list what is missing, **Approve** is absent.
6. Create a cost sheet in another currency (for example USD) and a Currency Exchange record; estimate: the rate is filled from it and shown.
7. Approve a Costed estimate: it locks, the enquiry shows *Approved Estimate*. **New Version**, save, approve: the first becomes Superseded.
8. Approve a new configuration of an opening, then try to approve an older estimate: you are told to save it first.
9. Run the reports *Estimate Versions* and *Estimate Bill of Materials*; print *NXG Estimate Sheet* and *NXG BOQ*.
10. Log in as a Costing Manager: cost sheet fields are read-only. As a Purchase Manager: rates are editable on a draft sheet.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Profile cost is cut length + wastage, per metre or per kg | `test_profile_per_metre_with_wastage`, `test_profile_per_kg_uses_weight` |
| 2 | Glass uses area and the sheet's glass wastage | `test_glass_area_with_sheet_wastage` |
| 3 | Finish is charged on gross profile except gaskets and pre-finished profiles | `TestFinish` |
| 4 | Cost chain overhead then margin matches hand calculation | `test_cost_build_up`, `test_end_to_end_numbers` |
| 5 | A missing rate is never priced as zero silently | `test_missing_rate_is_unpriced_not_zero_priced`, `test_missing_rates_keep_the_estimate_in_draft` |
| 6 | Currency conversion scales every figure and stores the rate | `test_currency_conversion_scales_everything`, `test_foreign_currency_sheet_uses_conversion_rate` |
| 7 | Opening quantity multiplies lines and the BOM | `test_aggregate_multiplies_by_opening_quantity`, `test_opening_quantity_multiplies_totals` |
| 8 | Approval locks, supersedes and links the enquiry | `test_approve_locks_supersedes_and_links_enquiry` |
| 9 | A changed configuration blocks a stale approval | `test_approval_refused_when_configuration_changed` |
| 10 | Draft cost sheets and other companies' sheets are refused | `test_cost_sheet_must_be_submitted_and_same_company` |
| 11 | Costing Manager cannot edit rates | `test_cost_rates_are_not_editable_by_costing_manager` |

## 12. Tests

| Layer | Count |
|---|---|
| Framework-free unit tests (all phases) | 135 |
| Browser-model parity cases (node) | 12 move cases and 4 snap cases |
| Bench integration tests (all phases) | 93 |

## 13. What comes next

Open from before: your Sidebar/Dock export and the first-run results for Phases 1 to 3.1. Phase 5 starts only after you approve this phase.


## Project rates (1.25.0)

| Need | Where | How it is calculated |
|---|---|---|
| Different material price for one project | Estimate > Project Rates > Material Rate Overrides | The override replaces the cost sheet rate for that profile, hardware, glass or accessory; an item the sheet does not price is added |
| Transport | Transport Quantity, Transport per Opening | Transport Amount = quantity x rate, converted to the estimate currency, spread over the openings by area |
| Labour | Labour Quantity, Labour per Opening | Labour Rate = quantity x rate, spread over the openings by unit |
| Rates that differ by opening | Opening Rates (one row per opening, made when the estimate is saved) | Labour Rate = Labour Quantity x Labour per Opening, Transport Amount = Transport Quantity x Transport per Opening, per opening, cost sheet currency. A row replaces the estimate's labour and transport for its opening. Rates start from the cost sheet (the opening's technology) and are never written back to it. Typing on a row marks it Individual; **Apply Rates** sets all openings, a series or ticked openings at once and skips Individual rows unless Overwrite is ticked; changing the shared rate moves the openings still on the old shared rate |
| Fixed contingency | Contingency Amount | Replaces Contingency %; spread in proportion to direct cost |

Defaults: Labour per Opening and Transport per Opening start from the cost sheet's conversion rate for the estimate's technology (the row for All when the openings mix technologies). Backward compatibility: with no quantity entered, labour and transport are priced from the cost sheet as before. Authorisation: Costing Manager and administrators change these fields; the cost sheet itself is edited by its own roles only.
