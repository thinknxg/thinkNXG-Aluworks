# thinkNXG Aluworks: Phase 7 - Production planning and cutting (0.7.0)

Phases 1 to 6 give you an approved quotation, a Sales Order and a stock-planned material requirement. Phase 7 turns the Sales Order into a workshop job: which bars to saw into which pieces, which offcuts to use first, how the glass nests on its sheets, and which stage each opening has reached.

It is **not** quality control, dispatch or installation (Phase 8 onward), and it does not talk to a saw, a CNC or a glass table.

## 1. What you decided

| Question | Your answer |
|---|---|
| Scope | Production orders, cutting lists, bar optimisation, glass cutting, offcuts |
| Bar cutting | Own first-fit-decreasing optimiser with kerf and end trim, per profile and colour |
| Glass | Cut list per glass type with sheet nesting (guillotine, rotation optional) |
| Offcuts | Reusable offcuts above a minimum length are stocked in Aluworks and used first by later orders |

## 2. What it does

1. **Production Order** (`PRD-00001`): one per Sales Order. Made from the Sales Order or the *Aluworks* menu; its openings come from the quotation, each starting at stage *Pending*.
2. **Plan Cutting** builds the **Cutting Plan** (`CUT-00001`) from the *approved configuration of each opening*: every profile piece and every glass pane, multiplied by the opening quantity.
3. **Profile bars**: pieces are grouped per profile and colour, then placed longest first into the first bar with room. Registered offcuts are tried first, shortest first. Saw kerf and end trim come from Aluworks Settings.
4. **Glass**: panes of one glass specification are nested on stock sheets in full-width strips, so every cut runs edge to edge. Rotation can be switched off for patterned or coated glass. Each sheet is drawn.
5. **Release to Workshop** commits the plan: the offcuts it uses are marked *Used* and the reusable remainders it makes are registered as new **Offcuts** (`OFC-00001`).
6. **Stages**: each opening moves *Pending, Cutting, Fabrication, Glazing, Ready*. A machine operator moves one step forward; a planner or supervisor can move any way. The order becomes *In Progress*, then *Completed* when every opening is *Ready*.
7. **Issue Stock** drafts one *Material Issue* stock entry from the requirement's active reservations. When the store submits it, those reservations become *Consumed*; cancelling it puts them back.

```mermaid
flowchart LR
    SO[Sales Order] --> PO[Production Order: Draft]
    PO -->|Plan Cutting| PL[Cutting Plan: Draft]
    PL -->|Release to Workshop| R[Order Released]
    R --> S[Stages per opening]
    S --> D[Completed]
    R -->|Issue Stock| SE[Draft Stock Entry]
    SE -->|submitted| C[Reservations Consumed]
    PL -.-> OF[Offcut register]
    OF -.->|used first| PL
```

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Planned: Plan Cutting
    Planned --> Planned: Plan Cutting Again
    Planned --> Released: Release to Workshop
    Released --> Planned: Reopen Cutting Plan
    Released --> InProgress: first stage move
    InProgress --> Completed: all openings Ready
    Completed --> InProgress: an opening moves back
    Draft --> Cancelled
    Planned --> Cancelled
    Released --> Cancelled: not started
```

## 3. How the bars are cut

For one profile and colour, with bar length *L*, end trim *t*, kerf *k*:

- A new bar offers `L - 2t` of usable length. An offcut offers its whole length.
- A piece of length *p* fits a bar already holding *n* pieces totalling *S* when `S + p + n*k <= usable`.
- A bar that is used up exactly needs no cut after its last piece, so `2003 mm` takes two `1000 mm` pieces with a `3 mm` kerf.
- What is left is a **reusable offcut** when it is at least the *Reusable Offcut Threshold*; otherwise it is scrap.
- `stock length = trim + pieces + kerf + remainder`, for every bar. Waste is trim, kerf and scrap; a reusable remainder is not waste, because it goes back into stock.

A piece longer than the usable bar is **not** silently dropped. It is listed under *Problems* and the plan cannot be released until it is fixed.

## 4. How the glass is nested

Panes of one glass specification go on stock sheets of that specification's size (or the default in Settings), losing the edge trim on all four sides, with the gap between pieces and strips. Panes are placed tallest first; each pane takes the orientation that gives the lower strip when rotation is allowed. This is a *guillotine* layout: every cut crosses the whole sheet or the whole strip, which is what a glass cutting table does.

## 5. Offcut register

- Offcuts are matched on **company, profile and colour**.
- Statuses: *Available, Used, Scrapped, Cancelled*. You can add an offcut by hand (for stock that is already on the shelf), give it a rack, and mark it *Scrapped*.
- *Use Registered Offcuts First* in Settings switches the whole idea off.
- Reopening a released plan returns the offcuts it used and cancels the ones it made. If another plan has already used one of those, the reopening is refused.

## 6. Assumptions

| # | Assumption |
|---|---|
| P1 | Cut lengths and glass sizes are the **final** sizes from the approved configuration; allowances for bead, rebate or glazing clearance are already in your calculation rules. |
| P2 | Profile pieces are cut as straight lengths. Mitre angles are printed on the cut list but do not change the length used, and the optimiser does not pair alternate mitres to save material. |
| P3 | One stock bar length per profile (its *Standard Bar Length*). A profile without one is planned on 6000 mm with a warning. |
| P4 | Offcuts are **profile only**. Glass offcuts are not registered. |
| P5 | An IGU or laminated unit is cut as one pane of the unit size; the supplier makes up the unit. |
| P6 | The cutting plan uses *whole bars*. The bars it needs can differ from the bars in the Material Requirement, which is estimated with a wastage percentage. The *Bars by Profile* table gives the plan figure next to the Item so purchasing can compare. |
| P7 | The soft reservation of Phase 6 stays inside Aluworks. thinkNXG ERP stock changes only when the store submits the *Material Issue* entry. |
| P8 | The issue quantity is what the requirement **reserved**, not what the cutting plan needs. If you reserved less than the plan needs, issue the balance in thinkNXG ERP. |
| P9 | The *Issue From Warehouse* must be a single warehouse inside the warehouse where the stock was reserved. |
| P10 | A machine operator moves an opening one stage forward only. Going back or skipping needs a planner or supervisor. |
| P11 | A released order can be cancelled only while every opening is still *Pending*. A Sales Order with started work cannot be cancelled until the work is moved back. |
| P12 | Planning checks that each opening's approved configuration is still the one that was quoted; if not, planning stops and asks for a re-estimate and re-quote. |
| P13 | A Sales Order must be **submitted** before its production order is released to the workshop. |
| P14 | Quantities are limited to 20,000 pieces per plan. |

## 7. External integration (flagged)

Nothing here drives a saw, a CNC machine, a glass table or an optimiser outside thinkNXG ERP. The cut list is a print format and a list on screen. A machine-ready export (for example an OptiCut or Schüco/Elumatec file) would be a separate, flagged integration for a later phase, and needs your machine make and file format.

## 8. Data model

| DocType | Purpose |
|---|---|
| NXG Production Order, NXG Production Opening | The job and the stage of each opening |
| NXG Cutting Plan | Summary, bars, pieces, glass sheets, glass pieces, glass drawing |
| NXG Cutting Summary, Bar, Piece | Child tables of the plan |
| NXG Glass Sheet, NXG Glass Piece | Child tables of the plan |
| NXG Offcut | The reusable remnant register |
| Custom Field | `Stock Entry.nxg_production_order` (a link only; nothing in thinkNXG ERP is changed) |
| Settings | Use offcuts first; glass sheet size, edge trim, gap and rotation |
| NXG Glass Specification | Optional own sheet size |

Hooks: Sales Order cancel (cancels an unstarted production order, refuses a started one); Stock Entry submit and cancel (consume or restore reservations).

## 9. Permissions

| Role | Access |
|---|---|
| Production Planner, Production Supervisor, Store Manager | Create and edit orders, plans and offcuts |
| Machine Operator | Read; moves openings forward through the **Move Opening** action only |
| Others (sales, project, purchase, QC, installation, management, accounts) | Read |

## 10. First-run checklist on a bench

1. `bench --site <site> migrate`, then restart. The *Production* card appears on the workspace.
2. In **Aluworks Settings**, check *Profile Cutting Defaults* (kerf, end trim, offcut threshold) and *Glass Cutting Defaults* (sheet size, trim, gap).
3. Give each profile a **Standard Bar Length**, and optionally give each glass specification its own sheet size.
4. Take a Sales Order that came from an accepted Aluworks quotation, submit it, and choose **Aluworks > Production Order**.
5. **Plan Cutting.** Check the bars, the cuts, the piece list and the glass drawing, and print the **NXG Cutting Plan**.
6. **Release to Workshop.** Open the **Offcut** list: the reusable remainders are there as *Available*.
7. Make a second order on the same profile and colour. Its plan should use those offcuts first.
8. **Move Opening** through the stages as a Machine Operator (one step), then as a supervisor (any step). Watch the progress and the status.
9. With a requirement planned and stock reserved, choose **Issue Stock**, open the draft Stock Entry and submit it. The reservations become *Consumed*.
10. Open **Production Progress**.

## 11. Acceptance criteria

- Every profile piece and every glass pane of every opening appears exactly once in the plan.
- No bar is overfilled; for every bar `stock = trim + pieces + kerf + remainder`.
- No glass pane overlaps another or leaves its sheet.
- A piece that cannot be cut blocks the release and is explained.
- A registered offcut is used before a new bar; reopening returns it.
- A machine operator cannot skip a stage; a cancelled order frees its offcuts.
- Submitting the issue entry consumes the reservations; cancelling it restores them.

## 12. Known limits

- First-fit-decreasing is fast and predictable, not optimal. A better packing (best-fit, or pairing pieces to a bar length) is a small change inside one function if your waste figures call for it.
- Strip nesting leaves unused space beside tall strips; a free-rectangle nesting could recover some of it.
- No machine export (see section 7).
- Quality checks, dispatch and installation are Phase 8 onward.

## 13. What was checked, and what was not

Checked by the generator's validator against the thinkNXG and thinkNXG ERP v16 source: 4,085 checks, 0 failures (DocType JSON, field names used in code, whitelisted methods, hooks, scripts, print formats, reports, permissions).

Unit tests that run without thinkNXG: 246 in total, of which 51 are new for Phase 7 (39 cutting rules covering bars, offcuts, kerf, trim, glass nesting, overlap and bounds; 12 production rules covering stages, progress, status and the locking rule below).

Integration tests written, **not yet run** (they need a bench): 29 for Phase 7 (production order, plan, release and reopen, offcut use, stages, cancel, stock-entry hooks, report, install). The app now holds 195 integration tests in all.

Not verified on a bench or in a browser: creating the documents above, the *Material Issue* stock entry, the Stock Entry and Sales Order hooks, the form scripts, the report and the print format. Please run section 10 and send what fails.

## 14. A Phase 6 defect fixed in this release

*Plan Materials* (Phase 6) locked the requirement with `Document.lock()` and then saved it. In thinkNXG v16 a saved document that is locked raises "This document is currently locked and queued", so planning would have failed on the first click. It now takes a database row lock (`for_update`), which holds for the transaction and does not block the save. The same lock protects *Release to Workshop* and *Reopen*. A unit test now fails if any service uses `.lock()` again.


## Finished goods stock (1.2.0)

1. On the order, set **Issue From Warehouse** (materials), optionally **Work in Progress Warehouse**, and **Finished Goods Warehouse**.
2. **Issue Stock** drafts the issue. With a work-in-progress warehouse it is a *Material Transfer for Manufacture*; submitting it consumes the reservations.
3. When every opening is Ready, choose **Receive Finished Goods**. One draft *Manufacture* entry per opening is created; the materials are shared across openings by quantity x area, so the parts add up exactly to what was issued or reserved. Submit each entry: the finished item `FG-<sales order>-<opening ref>` enters the Finished Goods Warehouse valued at the cost of its materials.
4. Dispatch the openings as before. The Delivery Note now delivers the finished item from the Finished Goods Warehouse, so stock and cost of goods sold follow the delivery.
5. The **Finished Goods Stock** report shows produced, delivered, in stock and value per opening.

If the materials were issued as a plain *Material Issue* (the previous behaviour), their cost has already left stock; cancel that entry and issue to work in progress, or keep delivering the non-stock opening item as before.
