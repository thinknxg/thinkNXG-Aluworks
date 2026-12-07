# Phase 10 - Dashboards, opening trace, go-live check and handover (1.0.0)

This is the final phase. It adds no new business documents; it reads what Phases 1 to 9 created.

## 1. What you decided

| Question | Decision |
|---|---|
| Scope | Management dashboards and KPIs; opening-wise traceability; go-live tools; hardening and handover |
| Dashboards | Standard thinkNXG Number Cards and Dashboard Charts on the Aluworks workspace |
| Mobile | None. Desktop only |
| Data import | thinkNXG's own Data Import and thinkNXG ERP Stock Reconciliation (no custom importer) |

## 2. What it does

```mermaid
flowchart LR
  ENQ[Enquiry] --> CFG[Configuration] --> QTN[Quotation] --> SO[Sales Order] --> PRD[Production]
  PRD --> FQC[Fabrication QC] --> LQC[Final QC] --> DSP[Dispatch and delivery] --> INS[Installation] --> WTY[Warranty]
```

1. **Dashboard.** An "At a Glance" section at the top of the Aluworks workspace: nine Number Cards (Open Enquiries, Quotations Awaiting Answer, Production In Progress, Failed Inspections, Loads On the Road, Open Snags, Open Service Requests, Active Warranties, E-Invoices Not Ready) and six charts (Enquiries by Status, Quotations by Status, Production Orders by Status, Open Snags by Severity, Service Requests by Cover, Enquiries Created per Month). They count all Companies the user can read; they are standard records shipped with the app.
2. **Opening trace.** For one opening, ten steps from Enquiry to Warranty, each Done, Active, Failed or Pending, with the document that proves it, a "Waiting at" line and a percent complete. Available as a **Trace** button on the Project Opening form (View menu), as the script report **NXG Opening Trace** (filter by Enquiry or Sales Order, one row per opening) and as the whitelisted `api.traceability.opening_trace`.
3. **Go-Live Check.** Report **NXG Go-Live Check** (Management User, thinkNXG Administrator, System Manager). Results are Pass, Warn or Fail; the site is "ready" when nothing fails. Fail: no product systems, profiles, layout templates, calculation rules or submitted cost sheet; a QC gate switched on with no template; no Company; a Company with no Tax Profile. Warn: no colours; profiles, hardware or glass without a stock Item; profiles without a bar length; no warranty terms or service item; missing tax number when an e-invoice scheme is set; no default sales tax template or warehouse; roles nobody holds.
4. **Handover documents.** `docs/USER_MANUAL.md` (by role), `docs/PERMISSIONS.md` (generated from the shipped DocType JSON) and `CHANGELOG.md`.

## 3. Rules in detail

- Trace quotation state: Accepted is Done; Rejected or Expired is Failed; any other state is Active. When several quotations carry the opening, the most advanced wins (Accepted, Issued, Approved, ...).
- Trace delivery: Done when delivered quantity reaches ordered; Active once anything is sent.
- QC steps use the latest finished inspection for that opening and stage; Failed means rework.
- Waiting at: the first step not Done; a Failed step is named "(failed)".
- Number Cards use `Document Type` count with fixed filters. No dynamic Company filter, because a user without a default Company would see zero.

## 4. Assumptions

1. Dashboards across all Companies are acceptable; per-Company cards can be added with a Company filter later.
2. Number Cards and charts respect the viewing user's document permissions in thinkNXG; a role without read on a DocType sees an error on that card, so give each role a suitable workspace view.
3. The trace reads existing links (Sales Order Item `nxg_project_opening`, quotation item `project_opening`, production opening, QC inspection, dispatch line, installation opening, warranty). Records created outside the app are not traced.
4. The go-live thresholds are judgement calls and are advice, not enforcement.
5. Opening data and stock are loaded with Data Import and Stock Reconciliation; this app ships no importer.

## 5. External integration (flagged)

None added. CAD/CNC, machines and tax authorities remain as stated in Phases 3, 7 and 9.

## 6. Files

`traceability/rules.py`, `traceability/service.py`, `golive/rules.py`, `golive/service.py`, `api/traceability.py`, two script reports, `aluworks_foundation/number_card/*` (9), `aluworks_foundation/dashboard_chart/*` (6), Project Opening client script addition, workspace additions.

## 7. First-run checklist on a bench

1. `bench get-app`, `bench --site <site> install-app thinknxg_aluworks`, `bench migrate`.
2. Open the Aluworks workspace; confirm the nine cards and six charts load (zeros are fine on an empty site).
3. Run **NXG Go-Live Check**; fix every Fail.
4. Load sample masters (Phase 1 command) and re-run the check.
5. Create one opening and walk it through the flow; press **Trace** after each stage.
6. Run `bench --site <site> run-tests --app thinknxg_aluworks`. This is the first real run of the integration tests of Phases 2 to 10; expect to fix some.

## 8. Acceptance criteria

- Workspace shows the dashboard section and the two new report links.
- Trace of a released opening shows Production Done and "Waiting at" Dispatch and delivery.
- Go-Live Check on an empty site reports Fail; after setup it reports ready.
- Unit tests pass; the integration tests pass on a bench.

## 9. Known limits

- Dashboard Charts for the monthly series use the creation date.
- The trace shows the latest warranty and installation only.
- Number Card filters were checked against the schema and by a count test, not rendered in a browser.

## 10. What was checked, and what was not

Checked: structural validator against the thinkNXG and thinkNXG ERP source (5,872 checks, 0 failures), 411 pure unit tests plus drawing-editor JS tests, report and card JSON shape.
Not checked: **nothing in this app has been run on a live bench**. That includes all integration tests, the delivery-note mapping, account and VAT template creation, and the dashboard rendering. Treat 1.0.0 as complete in scope and unproven in operation until the checklist above has been run.
