# thinkNXG Aluworks - Phase 6 (Procurement and Stock Planning)

*Delivered as `thinknxg_aluworks` 0.6.0. Phase 7 (production, work orders and cutting optimisation) is not started and waits for your approval of this phase. Phase 5 (0.5.1) is taken as approved, as you asked to start Phase 6.*

## 0. Status, decisions and assumptions

**Verified.** `tools/validate_app.py`: 3,474 checks against `frappe` and `erpnext` `version-16`, 0 failures. Every thinkNXG ERP field this phase reads or writes on Sales Order, Material Request, Material Request Item, Item, Bin and Warehouse was checked against the v16 source. 195 framework-free unit tests pass (32 new, covering unit conversion, requirement lines, bar rounding, reservation allocation, shortage and request quantities, the estimate match check and the required-by date). The print format was rendered with Jinja against a stand-in document.

**Not yet run.** Nothing here has run on a bench or in a browser: the 19 new integration tests (158 in the app), the creation of the requirement from a real estimate, the stock query on `Bin`, the draft Material Request, the Sales Order cancel hook, the daily refresh, the custom field, the form scripts, the report and the print. Run section 10 first and treat any failure as a Phase 6 defect.

**Your decisions.** Phase 6 is *procurement and stock planning*; production and cutting optimisation follow in Phase 7. The requirement comes from the approved estimate's bill of materials, frozen at the Sales Order. Shortages become draft Material Requests that the buyer converts to Purchase Orders. Stock is reserved softly inside Aluworks, per opening.

**Assumptions I made (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| P1 | One **NXG Material Requirement** per Sales Order (one open at a time). It is built from the order's quotation: each opening's approved configuration is run through the same estimate engine, with the estimate's own cost sheet and conversion rate, and stored. The result must equal the approved estimate's bill of materials; if configurations or masters changed since, building stops and asks you to re-estimate and re-quote. | Medium |
| P2 | The requirement can be built from a **draft** Sales Order (acceptance creates a draft), but **planning** (reserving and requesting) needs the Sales Order to be **submitted**. | Medium |
| P3 | Every material needs an **thinkNXG ERP Item**: the profile's, hardware's or glass specification's *thinkNXG ERP Item* link, or the accessory item itself. A material with no Item is listed under *Not Planned* and left out of stock checks and requests; it is never silently dropped. | High - fill the Item links on the masters first |
| P4 | **Profiles** are estimated in metres (cut length + wastage). If the Item is stocked in metres, metres are used; in kilograms, metres x weight per metre; in anything else (Nos, Bar), **bars** = metres / the profile's standard bar length. Whole units are bought: requirement and shortage round **up** to a whole bar. | High - tell me if your profile Items use another unit |
| P5 | **Glass** Items must be stocked in **square metres**; the estimate's m2 including wastage is used. Sheet sizes and glass cutting are Phase 7. A glass Item in another unit is flagged as a problem. | Medium |
| P6 | **Hardware and accessories** are counted in units, one to one. **Finishes** (powder coating, anodising) are a process, not stock, and are left out. | Low |
| P7 | **Reservation is soft and per opening.** Free stock = actual quantity in the chosen warehouse (and its children) less every active Aluworks reservation. Lines are served in opening order; planning only tops up, never takes stock another order holds, and never reserves more than the line needs. thinkNXG ERP stock is untouched. | Medium |
| P8 | Reservations stay **Active until the requirement is closed or cancelled**, or its Sales Order is cancelled. Consuming them against production issues is Phase 7. | Medium |
| P9 | The shortage is **required less reserved**. Quantities already on open Purchase Orders are shown (*On Open POs*) but **not** netted off, so purchasing decides. Each *Request Shortage* asks only for what has not been requested before, as **one draft Material Request** of type Purchase. | Medium |
| P10 | **Required by** = the Sales Order delivery date less *Order Materials Before Delivery (days)* (default 14), never earlier than today. | Low |
| P11 | The daily job **Refresh** tops up reservations of planned requirements as stock arrives. It does not create Material Requests by itself. | Low |
| P12 | Cancelling a requirement is refused while a **submitted** Material Request exists for it; cancel that first. Draft Material Requests are left for the buyer. | Low |
| P13 | **Offcuts.** Profile offcuts and the bar-by-bar cutting plan need the cutting lists of Phase 7, so this phase plans in whole bars with the estimate's wastage allowance and registers no offcuts. | Medium |

## 1. Business requirements

- Know, order by order and opening by opening, which materials are needed in which quantity and unit.
- Check stock before buying, hold stock for the order, and buy only the shortage.
- Keep the buyer in thinkNXG ERP's own purchasing flow (Material Request, Purchase Order).
- Keep the trail from a Material Request back to the Sales Order, the quotation, the estimate and each opening.

## 2. Functional specification

```mermaid
flowchart LR
  SO[Sales Order from an Aluworks quotation] -->|Material Requirement| REQ[NXG Material Requirement, Draft]
  EST[Approved estimate BOM] --> REQ
  REQ -->|Plan, Sales Order submitted| PL[Planned: stock reserved per opening]
  PL -->|Request Shortage| MR[Draft Material Request]
  MR -->|buyer| PO[Purchase Order]
  PL -->|daily refresh or Refresh Stock| PL
  PL -->|Close or Cancel, or Sales Order cancelled| REL[Reservations released]
```

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Planned: Plan Materials
  Planned --> Planned: Refresh Stock, Request Shortage
  Draft --> Closed: Close
  Planned --> Closed: Close
  Draft --> Cancelled: Cancel, or Sales Order cancelled
  Planned --> Cancelled: Cancel, or Sales Order cancelled
```

**Build.** For every opening of the quotation: the approved configuration's components are turned into material lines (the estimate engine), multiplied by the opening quantity, and converted to the stock unit of the item. The sum over openings is compared with the approved estimate's stored bill of materials before anything is saved.

**Plan.** Locks the requirement, reads the stock of the warehouse tree, reserves free stock line by line, recomputes the item table (required, on hand, held by other orders, on open POs, reserved, short, requested).

**Request.** One draft Material Request for the items still short and not yet requested, whole units for bars and pieces, with the Sales Order on each line and the requirement on the document.

## 3. Data model

| DocType | Purpose |
|---|---|
| NXG Material Requirement (`MRQ-#####`) | One per Sales Order: warehouse, required by, status, items and lines |
| NXG Requirement Line (child) | One material of one opening, in the estimate's unit and in the item's stock unit, with the reserved quantity |
| NXG Requirement Item (child) | One item, summed: required, on hand, held by others, on open POs, reserved, short, requested, Material Request |
| NXG Stock Reservation (`RSV-#####`) | Stock held for one opening line: Active or Released. Created by the app only |
| Custom field (not a core change) | `nxg_requirement` on Material Request |
| NXG Aluworks Settings | New: *Default Warehouse for Planning*, *Order Materials Before Delivery (days)* |

New module **Aluworks Procurement**; pure rules in `thinknxg_aluworks/procurement/rules.py`.

## 4. Backend

| File | Role |
|---|---|
| `procurement/rules.py` | Framework-free: unit kinds, stock quantity, requirement lines, summary, allocation, shortage, estimate match, required-by |
| `procurement/service.py` | Builds from the estimate, reads `Bin` stock and reservations, plans, requests, daily refresh, Sales Order cancel hook |
| `aluworks_procurement/doctype/nxg_material_requirement/...py` | Checks the order, refreshes the item table on save, plan, request, close |
| `api/procurement.py` | Whitelisted actions |
| `public/js/sales_order.js` | *Aluworks > Material Requirement* button on Sales Orders made from a quotation |

## 5. API (whitelisted, `api/procurement.py`)

| Function | Who | Does |
|---|---|---|
| `create_requirement(sales_order)` | create on the requirement | Returns the open requirement of the order, or builds one |
| `plan_requirement(requirement)` | write on the requirement | Plan or refresh: reserve free stock, update shortage |
| `request_materials(requirement)` | write on the requirement | Draft Material Request for the shortage not yet requested |
| `close_requirement(requirement, cancel=0)` | write on the requirement | Release reservations; close or cancel |

## 6. Validations

- The Sales Order exists, is not cancelled and was made from an Aluworks quotation.
- One open requirement per Sales Order.
- Building stops if an opening's approved configuration changed since the quotation, or if the rebuilt bill of materials differs from the estimate's.
- Planning needs a submitted Sales Order and a warehouse.
- Requesting needs a planned requirement; closing needs an open one; cancelling is refused with a submitted Material Request.
- Items that are missing, disabled or in an unusable unit are listed, not planned.

## 7. Workflow

Draft -> Planned -> Closed or Cancelled, as in section 2. No Workflow DocType; the rules are in the controller.

## 8. Permissions

| Role | Requirement | Reservation |
|---|---|---|
| Purchase Manager, Store Manager, Production Planner | Create, edit, plan, request | Read |
| System Manager, thinkNXG Administrator | Full | Full |
| Sales Executive, Sales Manager, Project Manager, Management User, Production Supervisor, Costing Manager, Accounts User | Read, print, report | Read |

The requirement holds quantities only, no cost or price.

## 9. External integration flags

No CAD, CNC or machine integration. No e-invoicing. The only thinkNXG ERP documents written are **Material Request** (draft, with one custom link field). Stock is only **read** (`Bin`); nothing is moved or reserved in thinkNXG ERP. Glass sheet sizes, bar cutting and offcuts are Phase 7.

## 10. Installation and first-run checklist

```bash
cd ~/frappe-bench
bench get-app /path/to/thinknxg_aluworks
bench --site your.site migrate                  # creates the new doctypes, custom field and hooks
bench --site your.site clear-cache && bench build --app thinknxg_aluworks
bench --site your.site run-tests --app thinknxg_aluworks
```

1. Masters: give every profile, hardware and glass specification its **thinkNXG ERP Item** (profiles in bars or metres, glass in square metres). Check the profile's *Standard Bar Length*.
2. Aluworks Settings > Procurement: set the default warehouse and the lead days.
3. Take an **accepted** quotation (Sales Order is a draft). On the quotation or Sales Order choose *Material Requirement*: lines by opening, the item table, and anything under *Not Planned* if an Item is missing.
4. Try *Plan Materials*: it refuses while the Sales Order is a draft. Submit the Sales Order and plan again: status Planned, reserved and short quantities appear, reservations exist (*View > Reservations*).
5. Put stock of one profile into the warehouse (a Stock Entry), press *Refresh Stock*: its reservation rises and its shortage falls.
6. *Request Shortage*: one draft Material Request, lines in the stock unit (whole bars), with the Sales Order on each line. Press it again: nothing more is requested.
7. Convert the Material Request to a Purchase Order in thinkNXG ERP as usual.
8. Run the *Material Shortage* report and print *NXG Material Requirement*.
9. Close the requirement: reservations show Released. Cancel the Sales Order of another planned requirement: it becomes Cancelled and its stock is free again.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Quantities convert correctly to metres, kilograms, bars, square metres and units | `TestStockQuantity`, `TestUom` |
| 2 | The requirement is per opening and scaled by quantity; missing items are flagged | `TestBuildLines`, `test_requirement_is_built_per_opening_from_the_estimate` |
| 3 | Bars and pieces round up over all openings | `TestSummary` |
| 4 | Reservation tops up, never over-reserves, never double-reserves | `TestAllocate`, `test_planning_reserves_only_what_is_in_stock`, `test_planning_twice_does_not_reserve_twice` |
| 5 | Only the shortage is requested, once | `TestPosition`, `test_the_shortage_is_requested_once_as_a_draft_material_request` |
| 6 | A changed estimate stops the build | `TestEstimateMatch`, `test_a_changed_estimate_stops_the_requirement` |
| 7 | Stock that arrives is reserved on refresh | `test_stock_that_arrives_is_reserved_on_refresh` |
| 8 | Closing and Sales Order cancellation release stock | `test_closing_releases_the_reservations`, `test_cancelling_the_sales_order_frees_the_stock` |
| 9 | One open requirement per order; planning needs a submitted order | `test_one_open_requirement_per_sales_order`, `test_planning_needs_a_submitted_sales_order` |
| 10 | Report and install checks | `test_shortage_report_lists_open_requirements`, `TestPhase6Install` |

## 12. Tests

| Layer | Count |
|---|---|
| Framework-free unit tests (all phases) | 195 |
| Browser-model parity cases (node) | 12 move cases and 4 snap cases |
| Bench integration tests (all phases) | 158 |

## 13. What comes next

Open from before: your Sidebar/Dock export and the first-run results for Phases 1 to 5. **Phase 7** (production planning, work orders, cutting lists and bar optimisation, glass cutting, offcuts, consuming reservations) starts only after you approve this phase.
