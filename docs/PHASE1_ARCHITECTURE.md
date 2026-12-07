# thinkNXG Aluworks - Phase 1 (Foundation): Architecture and Implementation Review

*Windows, Doors, Facades & Manufacturing Management System - powered by thinkNXG ERP (thinkNXG v16 / thinkNXG ERP v16)*

## 0. Status, decisions and open questions

**What this delivery is.** The Phase 1 foundation as an installable thinkNXG app (`thinknxg_aluworks` 0.1.0): app scaffold, branding, workspace, 18 roles, field-level cost permissions, 7 foundation/product-engineering DocTypes, idempotent thinkNXG ERP master data, optional sample data, and tests. Phases 2-10 are designed here but **not implemented**.

**What was verified, and what was not.**

| Verified | How |
|---|---|
| DocType JSON, field types, Link targets, `fetch_from`, `depends_on`, autoname, permissions, workspace keys, hook targets | `tools/validate_app.py` - static checks against shallow checkouts of `frappe` and `erpnext` `version-16` (Dec 2026) |
| Business rules (unit conversion, glass composition, profile weight, reinforcement, limits, role sets) | 37 framework-free unit tests, all passing |
| Controller `validate()` paths | Executed against a stubbed `frappe` module |
| **Not yet run:** installation on a live bench, the 22 integration tests (`test_nxg_*.py`, `test_foundation.py`), the desk UI | No bench in the build environment. Run section G on your bench first; treat any failure there as a Phase 1 defect. |

**Facts about v16 found in source (they shaped the design).**

1. thinkNXG v16 needs **Python 3.14** and **Node >= 24**; the test base class is `frappe.tests.IntegrationTestCase`.
2. Desk navigation is being replaced on the `version-16` branch: `Workspace Sidebar` / `Desktop Icon` are now an "inert archive" and apps ship `Sidebar` and `Dock` records instead. Because that schema is still moving, Phase 1 ships only the stable module **Workspace** (with shortcuts and card links) and leaves the Sidebar and Dock to be **exported from your bench in developer mode** (see Decisions taken).
3. `before_install` runs before DocTypes are synced, so roles that DocType permissions reference are created there (not in `after_install`).

**Assumptions I made (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| A1 | All lengths are stored in **millimetres** (3 dp); cm/in/m/ft are display conversions. | Low - one module (`utils/units.py`). |
| A2 | Aluminium, uPVC and wood share **one set of masters** (Product System / Series / Profile) with a `material_technology` discriminator and **three calculation engines** behind it. | High - drives Phases 3-4. |
| A3 | Profile stock is **one-dimensional**: a Profile Master carries a standard bar length; length-aware stock lives in Phase 6 (`NXG Profile Stock`, `NXG Offcut Register`) while thinkNXG ERP Item/Bin remain the financial ledger. | High - drives Phases 6-7. |
| A4 | Only 2 of the planned modules are registered now (Foundation, Product Engineering). Other modules are registered in the phase that delivers them, so the desk never shows empty modules. | Low. |
| A5 | Cost fields use **permlevel 1**; selling-price visibility will use **permlevel 2** (Phases 4-5). | Medium. |

**Decisions taken (your answers, 7 Dec 2026).**

| Topic | Decision | Effect |
|---|---|---|
| Market and tax | **Oman / UAE / GCC VAT only.** GST, HSN, e-way bill and India e-invoicing are dropped from the brief. | Phase 9 uses thinkNXG ERP tax templates per company (Oman OMR 5%, UAE AED 5%, others as added) and per-country e-invoicing adapters (Oman Fawtara, UAE Peppol PINT AE) reusing the existing thinkNXG Oman Fawtara and E-Invoice Hub work. |
| Deployment | **Multi-country in one site** (several Companies, each with its own currency and tax setup). | Every Aluworks transaction carries `company`; tax, currency, naming series and print format resolve per company. Master data (systems, series, profiles, glass, hardware) is shared across companies. Because a Currency field has no company, **purchase rates on the masters are reference values only**; costing always reads rates per company and currency on Cost Sheets (Phase 4). `NXG Aluworks Settings.default_company` is a convenience default, not a restriction. |
| Licence | **MIT** | `license.txt` and `hooks.py` updated. |
| Cost rates | Costing Manager is read-only; Administrator and Purchase Manager edit. | As built. |
| Navigation | You export the Sidebar and Dock from your bench and send them. | I commit them to the repo. |
| Branding | Logo and colours follow the thinkNXG product logo family (deep maroon `#2A0C0F`, brand red `#FF0000`, white). | New Aluworks logo and app mark delivered; CSS tokens updated. |

**Still open:** the full thinkNXG brand guideline (fonts, spacing) if one exists; the Sidebar and Dock export.

---

## A. System architecture

```mermaid
flowchart TB
    subgraph UX["Presentation - thinkNXG Desk v16"]
        WS["thinkNXG Aluworks workspace"]
        CFG["Window Configurator (Phase 3, thinkNXG UI + SVG)"]
        MOB["Mobile installation forms (Phase 8)"]
        DASH["Role dashboards (Phase 9)"]
    end
    subgraph APP["thinknxg_aluworks (custom app - no thinkNXG ERP core changes)"]
        direction TB
        API["api/ whitelisted services"]
        subgraph ENG["Calculation services (pure Python, unit-tested)"]
            ALU["calculators/aluminium"]
            UPV["calculators/upvc"]
            WOOD["calculators/wood"]
            COST["costing/"]
            CUT["cutting/ (1-D cutting stock)"]
        end
        RULES["Rule masters: NXG Calculation Rule / Cutting Rule (configurable formulas)"]
        MAST["Product masters: System, Series, Profile, Hardware, Glass, Finish"]
        TXN["Aluworks documents: Enquiry, Survey, Estimation, BOQ, Cost Sheet, Cutting Plan, Installation..."]
        BG["Background jobs (frappe.enqueue) - big projects"]
    end
    subgraph ERP["thinkNXG ERP v16 (reused as-is)"]
        STD["Customer, Item, Quotation, Sales Order, Project, BOM, Work Order, Job Card, Stock Entry, Purchase, Sales Invoice, Payment Entry, Timesheet"]
        ACC["Accounting, GST/tax templates, stock ledger"]
    end
    subgraph EXT["External (outside thinkNXG)"]
        CAD["CAD / DXF"]
        CNC["CNC / saw machine export"]
        GST["E-invoice / e-way bill provider"]
    end
    FW["thinkNXG Framework v16: ORM, permissions, workflow, print, reports, jobs, MariaDB, Redis"]
    WS --> API
    CFG --> API
    API --> ENG
    ENG --> RULES
    ENG --> MAST
    TXN --> ENG
    TXN --> STD
    BG --> ENG
    STD --> ACC
    APP --> FW
    ERP --> FW
    ENG -. later .-> CAD
    CUT -. later .-> CNC
    ACC -. Phase 9 .-> GST
```

**Design rules.**
- **Never edit thinkNXG ERP.** Extend with custom DocTypes, link fields, `doc_events`, custom fields and workflows.
- **Calculation lives in pure Python modules** (`calculators/`, `costing/`, `cutting/`), called by thin DocType controllers and APIs, and unit-tested without a site (Phase 1 already does this for the validators).
- **Formulas are data, not code.** Rule masters hold formulas per system/series; engines evaluate them in a restricted evaluator (the evaluator choice is a Phase 3 design task; no arbitrary `eval`).
- **Heavy work is queued** (estimating 1,000+ openings, cutting optimisation) via background jobs; forms never recompute on refresh.
- **One shared pipeline, three engines:** Estimation -> BOQ -> Cost Sheet -> Quotation is technology-neutral; only the *component generation* step differs per technology.

## B. Business process flow

```mermaid
flowchart LR
    ENQ["Enquiry"] --> SUR["Site Survey and Measurement"]
    SUR --> OPN["Project Openings"]
    OPN --> CFG["Product Configuration (design)"]
    CFG --> EST["Estimation"]
    EST --> BOQ["BOQ"]
    BOQ --> COSTS["Cost Sheet"]
    COSTS --> QTN["Quotation (revisions, approval)"]
    QTN -->|accepted| SO["Sales Order"]
    SO --> PRJ["Project + frozen specs"]
    PRJ --> MR["Material requirement"]
    MR --> PROC["Procurement (RFQ, PO, GRN)"]
    PROC --> STK["Length-aware stock + reservation"]
    STK --> PP["Production Plan"]
    PP --> CP["Cutting Plan (optimised)"]
    CP --> WO["Work Orders and Job Cards"]
    WO --> QC["Quality Inspection"]
    QC -->|pass| PK["Packing and labels (QR)"]
    QC -->|fail| RW["Rework / NCR"]
    RW --> WO
    PK --> DSP["Dispatch"]
    DSP --> INS["Installation + snag list"]
    INS --> HO["Handover"]
    HO --> WAR["Warranty registration"]
    WAR --> SVC["After-sales service"]
    WO -. actuals .-> ACT["Actual vs estimated costing"]
    COSTS -. estimate .-> ACT
```

Traceability key: every document stores `enquiry` and `project_opening` references, so any window can be followed from enquiry to installation (differentiator 5).

## C. Application module hierarchy

thinkNXG module names cannot contain `&`, so the functional areas map to the modules below. **Registered in Phase 1:** the first two only.

| thinkNXG module | Covers (from the brief) | Phase |
|---|---|---|
| **Aluworks Foundation** | Settings, workspace, roles, master-data bootstrap | **1** |
| **Aluworks Product Engineering** | Product library, series, profiles, hardware, glass, finishes; later configurator and rules | **1** (masters) / 3 |
| Aluworks CRM | CRM and Enquiry Management | 2 |
| Aluworks Survey | Site Survey and Measurement | 2 |
| Aluworks Estimation | Estimation and BOQ | 4 |
| Aluworks Costing | Product Costing | 4 |
| Aluworks Quotation | Quotation Management (revisions, approvals) | 5 |
| Aluworks Sales | Sales Order and project creation, Technical Documentation | 5 |
| Aluworks Procurement | Procurement and Supplier Management | 6 |
| Aluworks Inventory | Inventory, Warehouse, length-aware stock, offcuts | 6 |
| Aluworks Planning | Production Planning, Cutting Optimization | 7 |
| Aluworks Aluminium / uPVC / Wood | Technology-specific manufacturing routings | 7 |
| Aluworks Glass | Glass Processing Management | 7 |
| Aluworks Quality | Quality Control, NCR | 7 |
| Aluworks Dispatch | Packing and Dispatch | 8 |
| Aluworks Projects | Project Management and Installation | 8 |
| Aluworks Service | Service and Warranty | 8 |
| Aluworks Finance | Accounts and financial integration | 9 |
| Aluworks MIS | MIS and dashboards | 9 |

## D. Standard thinkNXG ERP vs custom DocType mapping

| Business object | Use standard thinkNXG ERP | Custom (`NXG ...`) | Link |
|---|---|---|---|
| Customer, Contact, Address, Supplier | Customer, Contact, Address, Supplier | - | Link fields |
| Lead / opportunity | Lead (optionally) | **NXG Enquiry**, NXG Enquiry Item | Enquiry -> Customer / Lead |
| Site visit | - | **NXG Site Survey**, NXG Site Measurement, NXG Project Opening | Survey -> Enquiry |
| Product masters | Item (stock/valuation/buying) | **NXG Product System, Series, Profile Master, Hardware Master, Glass Specification, Colour Finish** (Phase 1) | Profile/Hardware/Glass -> Item |
| Formulas | - | **NXG Calculation Rule, NXG Cutting Rule** | Rule -> System/Series |
| Configuration | - | **NXG Product Configuration**, Configuration Panel | Opening -> Configuration |
| Estimate, BOQ, cost | - | **NXG Estimation** (+Item, Component), **NXG BOQ** (+Item), **NXG Product Cost Sheet** (+Cost Component) | Estimation -> Opening |
| Quotation | **Quotation** (+ revision custom fields, workflow) | - | Quotation -> BOQ / Cost Sheet |
| Order, project | **Sales Order, Project, Task** | NXG Project Execution | SO -> Project |
| Purchasing | **Material Request, RFQ, Supplier Quotation, Purchase Order, Purchase Receipt** | - | - |
| Stock | **Warehouse, Bin, Stock Entry, Stock Reconciliation, Batch, UOM "Bar"** | **NXG Profile Stock, NXG Offcut Register, NXG Material Reservation, NXG Material Issue** | Profile Stock -> Item/Batch |
| Manufacturing | **BOM, Work Order, Job Card, Workstation, Operation** | **NXG Production Plan, Cutting Plan, Cutting Pattern, Production Operation, Production Inspection** | Plan -> Work Order |
| Quality | Quality Inspection (where it fits) | NXG Production Inspection, NCR | - |
| Delivery | **Delivery Note** | Packing/dispatch documents (Phase 8) | - |
| Installation, snag, warranty | Warranty Claim (reviewed in Phase 8) | **NXG Installation Schedule, Installation Report, Snag Register, Warranty Registration, Service Request** | -> Project Opening |
| Finance | **Sales/Purchase Invoice, Payment Entry, tax templates, Timesheet** | - | via Sales Order / Project |

## E. Database relationship design

```mermaid
erDiagram
    CUSTOMER ||--o{ NXG_ENQUIRY : raises
    NXG_ENQUIRY ||--o{ NXG_SITE_SURVEY : has
    NXG_SITE_SURVEY ||--o{ NXG_PROJECT_OPENING : measures
    NXG_PRODUCT_SYSTEM ||--o{ NXG_PRODUCT_SERIES : contains
    NXG_PRODUCT_SERIES ||--o{ NXG_PROFILE_MASTER : "profiles of"
    NXG_COLOUR_FINISH ||--o{ NXG_PROFILE_MASTER : finish
    NXG_COLOUR_FINISH ||--o{ NXG_HARDWARE_MASTER : finish
    ITEM ||--o| NXG_PROFILE_MASTER : "stock item"
    ITEM ||--o| NXG_HARDWARE_MASTER : "stock item"
    ITEM ||--o| NXG_GLASS_SPECIFICATION : "stock item"
    NXG_PROJECT_OPENING ||--|| NXG_PRODUCT_CONFIGURATION : configured_as
    NXG_PRODUCT_CONFIGURATION }o--|| NXG_PRODUCT_SERIES : uses
    NXG_PRODUCT_CONFIGURATION }o--o| NXG_GLASS_SPECIFICATION : glazing
    NXG_PRODUCT_CONFIGURATION ||--o{ NXG_ESTIMATION_ITEM : estimated_in
    NXG_ESTIMATION ||--o{ NXG_ESTIMATION_ITEM : lines
    NXG_ESTIMATION ||--|| NXG_BOQ : generates
    NXG_BOQ ||--|| NXG_PRODUCT_COST_SHEET : costed_by
    NXG_PRODUCT_COST_SHEET ||--o| QUOTATION : priced_into
    QUOTATION ||--o| SALES_ORDER : accepted_as
    SALES_ORDER ||--|| PROJECT : creates
    SALES_ORDER ||--o{ NXG_PRODUCTION_PLAN : demands
    NXG_PRODUCTION_PLAN ||--o{ NXG_CUTTING_PLAN : cuts
    NXG_PRODUCTION_PLAN ||--o{ WORK_ORDER : releases
    WORK_ORDER ||--o{ JOB_CARD : operations
    NXG_PROJECT_OPENING ||--o{ NXG_INSTALLATION_REPORT : installed_in
    NXG_PROJECT_OPENING ||--o| NXG_WARRANTY_REGISTRATION : covered_by
```

The **Phase 1** entities are the six master DocTypes plus settings; everything else is shown to fix the relationships the masters must support (Profile, Hardware and Glass already carry the `item` link, finish link and unique keys later documents will reference).

### Phase 1 DocType schema (implemented)

| DocType | Naming | Key fields | Rules enforced server-side |
|---|---|---|---|
| **NXG Aluworks Settings** (single) | single | company, display unit, costing method, wastage % x3, kerf, end trim, offcut threshold | non-negative kerf/trim/threshold; wastage in [0,100) |
| **NXG Colour Finish** | `field:finish_name` | type (powder / anodizing / lamination / polish ...), applicable technology, RAL, colour | unique name |
| **NXG Product System** | `field:system_name` | technology, category, operation, brand, supplier, thermal break, wastage override, **engine_key** (derived) | thermal break only for aluminium; engine key = `aluminium` / `upvc` / `wood` |
| **NXG Product Series** | `{system}-{series_code}` | width/height limits, sash weight, depths; technology and brand fetched | min <= max; `check_dimensions(w, h)` reusable by survey/configurator |
| **NXG Profile Master** | `PRF-#####` | code, role, series, finish, Item, section, weight/m, **standard bar length**, bar weight (derived), uPVC chambers + reinforcement, timber fields, **cost fields (permlevel 1)** | weight/m required for aluminium/uPVC; reinforcement only for uPVC and must reference a profile; unique (series, code, finish) |
| **NXG Hardware Master** | `HW-#####` | code, type, technology, brand, finish, Item, default usage basis, rated sash weight, **cost (permlevel 1)** | unique (code, finish) |
| **NXG Glass Specification** | `field:spec_name` | type, composition `6T+12A+6T`, thickness, panes, kg/m2, edge, tempered/laminated, spacer, gas, **cost (permlevel 1)** | composition parsed -> thickness, panes, weight, flags; IGU needs composition; double = 2 panes, triple = 3 |

All DocTypes have `track_changes` (audit/version history) enabled.

## F. Application folder structure (as generated)

```
thinknxg_aluworks/                       repository root
|-- pyproject.toml  README.md  license.txt  .gitignore  .editorconfig
|-- docs/PHASE1_ARCHITECTURE.md
|-- tools/validate_app.py                pre-packaging validation (static checks + unit tests)
`-- thinknxg_aluworks/                   python package
    |-- __init__.py  hooks.py  modules.txt  patches.txt  install.py
    |-- config/  patches/v1_0/  templates/includes/
    |-- aluworks_foundation/             MODULE "Aluworks Foundation"
    |   |-- doctype/nxg_aluworks_settings/
    |   `-- workspace/thinknxg_aluworks/thinknxg_aluworks.json
    |-- aluworks_product_engineering/    MODULE "Aluworks Product Engineering"
    |   `-- doctype/ nxg_colour_finish  nxg_product_system  nxg_product_series
    |                nxg_profile_master  nxg_hardware_master  nxg_glass_specification
    |-- api/system.py                    get_app_info, convert_length (whitelisted)
    |-- utils/                           units, glass, validators, limits, engines, permissions, errors
    |-- setup/                           roles, master_data (UOM Bar + 9 Item Groups), sample_data (SAMPLE-*)
    |-- calculators/{aluminium,upvc,wood}/  costing/  cutting/      reserved, empty until Phases 3-7
    |-- public/{css,js,images}/          brand tokens, logo, app mark, client helpers
    `-- tests/                           test_units, test_glass, test_validators, test_limits_engines,
                                         test_roles_spec  (no site needed)  +  test_foundation (bench)
```

Each DocType folder holds `.json` (schema), `.py` (controller with generated type block), `test_*.py` (bench integration test) and, where needed, `.js`.

## G. Installation procedure (thinkNXG / thinkNXG ERP v16)

```bash
bench init --frappe-branch version-16 --python python3.14 frappe-bench && cd frappe-bench
bench get-app --branch version-16 erpnext
bench get-app thinknxg_aluworks <git-url-or-local-path>
bench new-site aluworks.localhost --admin-password admin
bench --site aluworks.localhost install-app erpnext
bench --site aluworks.localhost install-app thinknxg_aluworks
bench --site aluworks.localhost execute thinknxg_aluworks.setup.sample_data.load_sample_masters   # optional demo data
bench build --app thinknxg_aluworks && bench start
```

Install order inside `install-app`: `before_install` creates roles -> DocTypes and workspace sync -> `after_install` creates UOM *Bar*, nine Item Groups and the default company in Settings. `bench migrate` re-runs the idempotent role and master-data steps.

**First-run acceptance checklist** (do this once before Phase 2):

1. `bench --site aluworks.localhost set-config allow_tests true` then `bench --site aluworks.localhost run-tests --app thinknxg_aluworks` - all green.
2. Open `/desk/thinknxg-aluworks` as Administrator: workspace shows 7 shortcuts and two cards.
3. Create a Product System -> Series -> Profile (aluminium, 1.2 kg/m, 6000 mm): bar weight shows 7.2 kg.
4. Log in as a user with only *Sales Executive*: the profile form shows **no cost section**; *Costing Manager* sees it (read-only) and *Purchase Manager* can edit it.
5. In developer mode, export the Sidebar and Dock for the app and commit them (see Decisions taken).

## H. Branding and workspace design

- **Identity:** app title "thinkNXG Aluworks", subtitle "Windows, Doors, Facades & Manufacturing Management System", line "Powered by thinkNXG ERP". The logo (horizontal) and app mark (square tile) are SVGs in `public/images/`, drawn in the same construction as the thinkNXG Estimate logo: maroon tile, tilted red accent tile, white rounded-stroke glyph (an **A** for Aluworks, with a red window pane at the corner), wired to `app_logo_url` and the Apps screen.
- **Tokens (CSS variables):** `--nxg-primary #FF0000`, `--nxg-accent #2A0C0F`, `--nxg-ink #2A0C0F`, `--nxg-steel #5B6B7C`, `--nxg-surface #F5F7FA`, radius 8 px, taken from the thinkNXG logo family.
- **Workspace "thinkNXG Aluworks"** (route `/desk/thinknxg-aluworks`): header and tagline, a *Quick Access* row of seven shortcuts (Settings, Product Systems, Product Series, Profiles, Hardware, Glass, Colours & Finishes) and two cards (*Product Engineering Masters*, *Foundation*). The navigation list from the brief (Dashboard, CRM, Enquiries ... Settings) is filled in phase by phase as each module lands; adding it now would link to documents that do not exist.
- **Print formats and dashboards:** branded quotation/production layouts arrive with Phases 5 and 7; role dashboards with Phase 9.

## I-J. Foundation roles, permissions and tests

**Roles (18, created in `before_install`):** thinkNXG Administrator, Sales Executive, Sales Manager, Survey Engineer, Estimation Engineer, Design Engineer, Costing Manager, Purchase Manager, Store Manager, Production Planner, Machine Operator, Production Supervisor, Quality Inspector, Project Manager, Installation Supervisor, Service Engineer, Accounts User (thinkNXG ERP's existing role is reused), Management User.

| Capability on the Phase 1 masters | System Manager, thinkNXG Administrator | Design Engineer, Purchase Manager | All other Aluworks roles |
|---|---|---|---|
| Read, report, export, print | yes | yes | yes |
| Create / write | yes | yes | no |
| Delete / import | yes | no | no |
| **Cost fields** (permlevel 1: profile rates, hardware rate, glass rate) | read + write | Purchase Manager: read + write; Design Engineer: **no access** | Costing Manager, Management User, Accounts User: read only; everyone else: hidden |

*Settings:* read for every Aluworks role; write for System Manager and thinkNXG Administrator only. `utils/permissions.py` exposes `user_can_view_cost()` so reports, print formats and APIs apply the same rule. Selling-price visibility (permlevel 2) is added with the Estimation and Quotation DocTypes.

*Design note:* thinkNXG needs document-level write before a permlevel-1 field can be saved, so only roles that may edit the master (Administrator, Purchase Manager) can edit cost rates. Costing Manager reads them; rates used in costing are set on Cost Sheets in Phase 4. To let Costing Manager edit rates directly, add the role to `MASTER_WRITE_ROLES` and `COST_WRITE_ROLES`.

**Tests delivered:**

| Suite | Runs where | Count / scope |
|---|---|---|
| `tests/test_units.py`, `test_glass.py`, `test_validators.py`, `test_limits_engines.py`, `test_roles_spec.py` | anywhere (no site) | 37 tests, passing |
| `test_nxg_*.py` in each DocType folder | bench | 16 tests: derived values, uniqueness, rejection rules, cost permlevel |
| `tests/test_foundation.py` | bench | 6 tests: roles, Item Groups + UOM, workspace, DocType registration, API, idempotent sample loader |

**Acceptance criteria for Phase 1** are the first-run checklist in section G.

## Calculation architecture (preview for Phases 3-4)

Aluminium, uPVC and wood have separate engines behind one interface (`calculate(opening, configuration, rules) -> components`), producing the same `Estimation Component` rows (item/profile, length, qty, area, weight, wastage). Everything after that - BOQ, costing, quotation, material requirement, cutting - is technology-neutral.

| Engine | Inputs | Components (from the brief) | Configurable rule examples |
|---|---|---|---|
| Aluminium | W, H, panels, tracks, series, finish, glass, hardware | frame / sash / mullion / transom / interlock / bead / gasket lengths, hardware qty, fasteners, glass area, kg | per-series deductions for frame-to-sash, machining allowance, glazing clearance |
| uPVC | as above + chambers, reinforcement | frame / sash / mullion / transom, steel reinforcement, beads, gaskets, **weld allowance per corner**, drainage | weld loss (mm per weld), reinforcement per profile, bead cut = glass opening +/- clearance |
| Wood | section sizes, species, joinery | stiles, rails, panels, mouldings, **volume (m3)**, adhesives, finishing, wastage | tenon allowance, panel groove depth, species wastage |

Formulas are stored on `NXG Calculation Rule` (per system/series, versioned, with an effective date) and evaluated by a restricted evaluator; a rule change never silently alters an approved estimate because each Estimation snapshots the rule version it used. **Estimation -> costing -> production link:** Estimation Components feed the Cost Sheet (rate x qty x wastage + processing + overhead), the Material Requirement (reserved against length-aware stock) and the Cutting Plan (cut lengths grouped by profile code and finish), so estimated and actual consumption are comparable by component (differentiator 4).

## Items that need external CAD, CNC or machine integration

| Feature | Why external | Planned approach |
|---|---|---|
| Engineering-grade CAD, DXF/DWG export | an ERP form is not a CAD kernel | Phase 3 produces SVG elevations and a neutral geometry JSON; DXF through a separate library/service later |
| CNC machining and saw machine files | vendor formats and post-processors | export cutting patterns as CSV/JSON; vendor adapter per machine |
| E-invoice IRN, e-way bill | government / GSP APIs | Phase 9 via a provider integration |
| Barcode/QR label printers | hardware | Phase 8 print formats |

## Phase 2 preview (awaiting your approval)

NXG Enquiry (+ Item), follow-up reminders, lead conversion, assignment, lost reasons, conversion report; NXG Site Survey, NXG Site Measurement and NXG Project Opening with mm/cm/in entry (using the Phase 1 unit module), series-limit checks (`check_dimensions`), revision history and approval; opening-wise and floor-wise schedules.

**Stopping here for review, as instructed.**
