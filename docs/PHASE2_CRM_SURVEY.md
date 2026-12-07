# thinkNXG Aluworks - Phase 2 (CRM & Enquiry, Site Survey & Measurement)

*Delivered as `thinknxg_aluworks` 0.2.0 on top of the approved Phase 1 foundation. Phases 3-10 are not started.*

## 0. Status, assumptions and open points

**Verified.** `tools/validate_app.py` (1,441 static checks against `frappe` and `erpnext` `version-16`, 0 failures) and 53 framework-free unit tests (16 new: 7 enquiry rules, 9 survey). Controller `validate()` paths were run against a stubbed `frappe`.

**Not yet run.** The 18 new integration tests (40 in total with Phase 1), the desk forms, the two reports and the print format have **not** been run on a live bench. Run section 10 on your bench; treat any failure as a Phase 2 defect.

**v16 facts found in source that shaped the build.**

1. `Lead.source` links to **UTM Source** (there is no "Lead Source" DocType in v16). `NXG Enquiry.enquiry_source` links to UTM Source so Lead and Enquiry share one list.
2. Lost reasons reuse thinkNXG ERP **Quotation Lost Reason**, so Phase 5 quotations and enquiries report on the same reasons.
3. `frappe.model.open_mapped_doc` calls a whitelisted `(source_name, target_doc=None)` method that returns `get_mapped_doc(...)`; `make_site_survey` follows that contract.
4. `assign_to.add` already de-duplicates open ToDos per user, and `assign_to.clear` removes all assignments. Enquiry assignment uses both.

**Assumptions (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| B1 | An enquiry can have **several surveys over time**. A re-survey is done by *amending* the submitted survey. Submitting upserts one **Project Opening per opening key** (`enquiry + building + floor + room + opening ref`), so identity survives revisions. | High - drives Phase 3-5 traceability. |
| B2 | **Revised-measurement history** is the amend chain (`amended_from`) plus the `revision` counter on each Project Opening and the document version log. No separate history table. | Low. |
| B3 | A **lintel of 0 means "not recorded"**; a sill of 0 is a valid floor-level sill. | Low - `utils/survey.py`. |
| B4 | Series size limits give **warnings**, not errors, at survey time (a surveyor records what is on site; Phase 3 configuration enforces limits). | Medium. |
| B5 | Sales Executives see **all** enquiries (team visibility), not only their own. | Medium - tell me if you want owner-only (adds `if_owner`). |
| B6 | Enquiry money is in the **company currency** (`currency` fetched from the Company). The conversion report sums values as stored, so filter by Company when you run several currencies. | Medium. |
| B7 | Photos and sketches are **file attachments** per opening row. Freehand drawing and CAD import are not built (see 9). | Low. |

## 1. Business requirements

| Need | How Phase 2 meets it |
|---|---|
| Never lose an enquiry; know who owns it | Automatic number `ENQ-YYYY-#####`, one assigned sales representative, ToDo assignment, full change history |
| Chase customers on time | Follow-up table drives *Last contacted* and *Next follow-up*; daily scheduler creates ToDo reminders |
| Know why we lose | Lost needs a reason (Quotation Lost Reason) and remarks; reopening is allowed |
| See what converts | *NXG Enquiry Conversion* report by month, sales rep, source, material or project type |
| Measure once, use everywhere | Survey rows in mm/cm/in, stored in mm, become **Project Openings** - the unit later phases attach configuration, BOQ and production to |
| Customer sign-off on measurements | Customer approval block (who and when mandatory) plus surveyor submit; amend to revise |

## 2. Functional specification

**Enquiry flow.** Create manually, from a Lead (button on the Lead form), or via API. Statuses: *Open, Survey Pending, Survey Done, Estimation, Quoted, Negotiation, Won, Lost, On Hold*. Sales moves status freely except: **Won is final**; **Lost can only go back to Open or On Hold**. Submitting a survey moves *Open/Survey Pending* to *Survey Done*. Buttons: Create > Site Survey / Customer; Status > Mark Won / Mark Lost (dialog) / Reopen; View > Openings, Site Surveys.

**Lead and customer conversion.** *Create > Aluworks Enquiry* on a Lead pre-fills customer, contact, source and owner. *Create > Customer* on an enquiry creates a Customer (default group and territory from Selling Settings) and a Contact with phone, email and the Customer link, then links the enquiry.

**Survey flow.** Enquiry > Create > Site Survey. The surveyor enters openings (building, floor, room, opening ref, category, qty, unit, width, height, wall thickness, sill, lintel, installation, direction, frame, conditions, photo, sketch). The form converts to mm live; the server recomputes mm, totals and area. **Submit** = measurements approved: openings are created or revised. **Cancel** marks that survey's openings *Superseded*; the amended survey re-activates them with `revision + 1`.

**Reports and print.** *NXG Opening Schedule* (opening-wise, filter by building/floor/status, optional floor-wise summary, floors ordered basement > ground > upper > roof). *NXG Measurement Sheet* print format for the site clipboard with signature block.

## 3. Data model

```mermaid
erDiagram
    LEAD ||--o{ NXG_ENQUIRY : "converts to"
    CUSTOMER ||--o{ NXG_ENQUIRY : "owns"
    NXG_ENQUIRY ||--|{ NXG_ENQUIRY_ITEM : "requirement lines"
    NXG_ENQUIRY ||--o{ NXG_ENQUIRY_FOLLOW_UP : "communication"
    NXG_ENQUIRY ||--o{ NXG_SITE_SURVEY : "surveyed by"
    NXG_SITE_SURVEY ||--|{ NXG_SITE_MEASUREMENT : "rows"
    NXG_SITE_SURVEY ||--o{ NXG_PROJECT_OPENING : "creates or revises"
    NXG_ENQUIRY ||--o{ NXG_PROJECT_OPENING : "has"
    NXG_PROJECT_OPENING }o--|| NXG_PRODUCT_SYSTEM : "optional"
    NXG_PROJECT_OPENING }o--|| NXG_PRODUCT_SERIES : "optional"
```

| DocType | Type | Naming | Key fields |
|---|---|---|---|
| NXG Enquiry | master document | `ENQ-{YYYY}-{#####}` | company, customer/lead, project (name, location, type), contact, architect, contractor, sales rep, source, product category, material type, expected order date, estimated value, status, follow-ups, lost reason |
| NXG Enquiry Item | child | - | category, material, system, approx qty and area |
| NXG Enquiry Follow Up | child | - | date, mode (call/email/WhatsApp/visit/meeting), spoken with, notes, next date, done by |
| NXG Site Survey | **submittable** | `SSV-{YYYY}-{#####}` | enquiry, surveyor, date, site contact, measurements, totals, customer approval, site notes |
| NXG Site Measurement | child | - | location, opening ref, category, qty, unit, width, height, `width_mm`, `height_mm`, wall, sill, lintel, installation, direction, frame, conditions, photo, sketch |
| NXG Project Opening | master document | `OPN-{#####}` | `opening_key` (hidden, unique), enquiry, source survey, revision, status (Active/Superseded/Cancelled), full measured data, area |

Project Opening is deliberately the join point: Phase 3 adds product configuration to it, Phase 4 the BOQ lines.

## 4. Backend (Python)

| File | Role |
|---|---|
| `utils/enquiry_rules.py` | status transitions, validation, follow-up summary, reminder rule, conversion statistics (pure) |
| `utils/survey.py` | unit normalisation, row validation, opening key, duplicate detection, totals, floor ordering and floor summary (pure) |
| `aluworks_crm/doctype/nxg_enquiry/nxg_enquiry.py` | validate, status guard, assignment sync |
| `aluworks_survey/doctype/nxg_site_survey/nxg_site_survey.py` | validate, series warnings, `on_submit` upsert, `on_cancel` supersede |
| `aluworks_survey/doctype/nxg_project_opening/nxg_project_opening.py` | derived area and key, revision on manual size change |
| `aluworks_crm/reminders.py` | daily job `send_followup_reminders` (idempotent per enquiry, user and date) |

## 5. API (whitelisted)

| Method | Purpose |
|---|---|
| `thinknxg_aluworks.api.enquiry.make_site_survey(source_name, target_doc=None)` | mapped draft survey from an enquiry |
| `thinknxg_aluworks.api.enquiry.make_customer(enquiry)` | Customer + Contact, links the enquiry (needs write on the enquiry and create on Customer) |
| `thinknxg_aluworks.api.enquiry.create_enquiry_from_lead(lead)` | unsaved enquiry pre-filled from a Lead |
| `thinknxg_aluworks.api.system.convert_length(value, from_unit, to_unit)` | from Phase 1; used for unit conversion |

## 6. Validations

Enquiry: mobile or email required; expected order date not before enquiry date; value not negative; Lost needs a reason; Won final; Lost reopens only to Open/On Hold; follow-up next date not before its date; lost reason cleared when status is not Lost; no next follow-up on Won/Lost.
Survey: at least one row; floor and opening ref required; width and height above zero; qty at least 1; unit mm/cm/in (others rejected); wall thickness not negative; **lintel above sill**; **no duplicate opening** (case and spacing insensitive); approval needs *approved by* and *date*; enquiry must not be Won/Lost; series limit **warnings**.
Opening: same row rules, area derived, key derived.

## 7. Workflow

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> SurveyPending
    Open --> SurveyDone: survey submitted
    SurveyPending --> SurveyDone: survey submitted
    SurveyDone --> Estimation
    Estimation --> Quoted
    Quoted --> Negotiation
    Negotiation --> Won
    Quoted --> Won
    Open --> Lost: reason required
    Quoted --> Lost
    Negotiation --> Lost
    Open --> OnHold
    OnHold --> Open
    Lost --> Open: reopen
    Won --> [*]
```

The status is a Select with server-enforced rules (not a Workflow DocType) so that automation in later phases can move it without workflow-engine permissions. Tell me if you prefer a Workflow DocType with approvals.

## 8. Permissions

| Role | Enquiry | Site Survey | Project Opening |
|---|---|---|---|
| Sales Manager | full | read | read |
| Sales Executive | create, write | read | read |
| Survey Engineer | read | full, submit, cancel, amend | create, write |
| Design Engineer | read | read | create, write |
| Estimation Engineer, Costing Manager, Project Manager, Management User | read | read | read |
| Production, Installation, Purchase roles | - | read | read |
| thinkNXG Administrator / System Manager | full | full | full |

No cost or price fields exist in Phase 2, so there are no permlevel-1 fields on these DocTypes.

## 9. External integration flags

* **Photos and sketches** are attachments. Mobile capture works through the browser; a dedicated offline survey app and freehand sketch pad are **not** built.
* **CAD / drawing import** and **CNC or machine export** are not part of Phase 2.
* **WhatsApp and email logging** is manual (follow-up rows). Automatic capture needs your channel provider; flagged for a later phase.

## 10. Installation and first-run checklist

```bash
cd frappe-bench
bench get-app thinknxg_aluworks <path-or-git-url>      # or pull the new version
bench --site <site> migrate
bench --site <site> clear-cache && bench build --app thinknxg_aluworks
bench --site <site> set-config allow_tests true
bench --site <site> run-tests --app thinknxg_aluworks   # 40 integration tests
```

1. Open **thinkNXG Aluworks**: new cards *CRM and Survey* and *CRM and Survey Reports*.
2. Create an Enquiry; add a follow-up; confirm the ToDo is assigned to the sales rep.
3. Enquiry > Create > Site Survey; enter a row in **inches**, check the mm columns; submit.
4. Confirm a Project Opening exists, enquiry is *Survey Done*, and the print format *NXG Measurement Sheet* renders.
5. Cancel then amend the survey with a changed width; the opening shows revision 2.
6. Run both reports. Run `bench --site <site> execute thinknxg_aluworks.aluworks_crm.reminders.send_followup_reminders`.
7. Open a Lead; confirm *Create > Aluworks Enquiry*.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Enquiry numbers are sequential per year and unique | `test_naming_and_defaults` |
| 2 | An enquiry without contact details is rejected | `test_contact_required` |
| 3 | Lost needs a reason; Won cannot be reopened | `test_lost_needs_reason_and_won_is_final` |
| 4 | Follow-ups derive last/next dates and create an assignment | `test_follow_up_summary_and_assignment` |
| 5 | Reminder job never duplicates a ToDo | `test_reminder_job_is_idempotent` |
| 6 | Cm and inch entries are stored in mm with correct totals | `test_derived_values_and_totals`, unit tests |
| 7 | Duplicate openings in one survey are rejected | `test_duplicate_opening_rejected` |
| 8 | Submit creates openings and advances the enquiry | `test_submit_creates_openings_and_updates_enquiry` |
| 9 | Cancel supersedes, amend revises (revision 2) | `test_amend_revises_opening_and_cancel_supersedes` |
| 10 | Lintel must be above sill | unit and `test_lintel_must_be_above_sill` |
| 11 | Reports and print format are installed | `test_doctypes_and_reports_present` |

## 12. Tests

| Layer | Count | Where |
|---|---|---|
| Framework-free unit tests (all phases) | 53 | `tests/test_*.py`, run by `tools/validate_app.py` |
| Integration tests on a bench (all phases) | 40 | `doctype/*/test_*.py`, `tests/test_foundation*.py` |

## 13. Decisions I need from you before Phase 3

See the message accompanying this delivery.
