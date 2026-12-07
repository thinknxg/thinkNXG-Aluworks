# thinkNXG Aluworks: Phase 8 - Quality control, dispatch and installation (0.8.0)

Phase 7 leaves each opening at a production stage. Phase 8 proves the work is good, sends it to site, fits it and hands it over: inspection checklists per opening, a dispatch note that raises an thinkNXG ERP Delivery Note, and an installation job with snags and a customer sign-off.

It is **not** warranty or service, tax templates or e-invoicing (Phase 9), and it does not talk to a handheld scanner, a GPS tracker or a signature pad.

## 1. What you decided

| Question | Your answer |
|---|---|
| Scope | Quality control, dispatch and installation |
| Quality control | Checklist templates per product system, inspected per opening at Fabrication and before dispatch; failures need rework and re-inspection |
| Dispatch | A dispatch note per Sales Order with openings loaded, quantities, vehicle and driver; creates a draft thinkNXG ERP Delivery Note |
| Installation | A job per site and crew, per-opening status, snag list, customer handover sign-off |

## 2. What it does

1. **QC Template**: a checklist for one stage (*Fabrication* or *Final*), for one product system or for all. Each check is *Pass/Fail* or a *Measurement* with a target and a tolerance. A template for the opening's own product system wins over a general one.
2. **QC Inspection** (`QCI-00001`): started from the production order (*Actions > Inspect Opening*). It copies the template's checks. A measurement is judged from the value typed (inside target ± tolerance passes); a Pass/Fail check is set by the inspector. *Complete Inspection* closes it as **Passed** or **Failed**. It cannot be completed while a mandatory check is blank, and a completed inspection cannot be edited or deleted.
3. **Rework**: after a failure, start a new inspection of the same opening and stage. It is numbered attempt 2, 3 and so on; the latest completed one counts.
4. **Fabrication gate**: an opening cannot move to *Glazing* (or beyond) until its latest Fabrication inspection has passed. Switch off with *Require Fabrication QC*.
5. **Final inspection** needs the opening to be *Ready*. Dispatch needs it to have passed (switch off with *Require Final QC*).
6. **Dispatch Note** (`DSP-00001`): from the Sales Order (*Aluworks > Dispatch Note*), pre-loaded with every Ready opening still to send. Edit quantities for a partial delivery; add vehicle, driver and address. *Dispatch* checks stage, final inspection and quantities, then creates a **draft Delivery Note** mapped from the Sales Order with only the loaded openings and quantities. *Mark Delivered* records who received it. The print has a signature block for the customer.
7. **Installation Job** (`INS-00001`): from the Sales Order (*Aluworks > Installation Job*), loaded with every fully delivered opening not on another open job. Add the crew. Move each opening *Pending, In Progress, Installed*.
8. **Snags**: defects found during or after fitting (*Minor, Major, Critical*). *Open > Fixed > Closed*.
9. **Handover**: once every opening is installed and no snag is open, *Hand Over* records who accepted it and completes the job. Print the **Handover Certificate**.

```mermaid
flowchart LR
    PO[Production order] -->|Fabrication| F[Fabrication inspection]
    F -->|Passed| G[Glazing and Ready]
    F -->|Failed| RW[Rework, new inspection]
    RW --> F
    G --> FI[Final inspection]
    FI -->|Passed| DN[Dispatch note]
    DN -->|Dispatch| DR[Draft Delivery Note]
    DN -->|Mark Delivered| DL[Delivered]
    DL --> IJ[Installation job]
    IJ --> SN[Snags]
    IJ -->|all installed, none open| H[Handover]
```

```mermaid
stateDiagram-v2
    [*] --> Scheduled
    Scheduled --> InProgress: an opening started
    InProgress --> Snagging: all installed, snags open
    InProgress --> HandoverPending: all installed, no snags
    Snagging --> HandoverPending: last snag closed
    HandoverPending --> Snagging: new snag
    HandoverPending --> InProgress: an opening moved back
    HandoverPending --> Completed: Hand Over
    Scheduled --> Cancelled
```

## 3. Rules in detail

- **Measurement**: passes when `|measured - target| <= tolerance`. A measured value of 0 counts as "not measured" unless the target itself is 0.
- **Verdict**: *Failed* if any check failed, *Passed* if all passed, still open while a mandatory check has no result. Optional checks may stay blank.
- **Quantities**: an opening may be sent in parts. The total of Dispatched and Delivered notes can never exceed the quantity ordered. A cancelled note frees its quantity.
- **Installation**: an opening goes on a job only when it is fully delivered (Delivered notes, not just Dispatched) and is not on another open job.
- **Progress**: *Pending* 0, *In Progress* 50, *Installed* 100, weighted by quantity.
- **Job status** follows the openings and the snags; *Completed* and *Cancelled* are final. A job whose fitting has started cannot be cancelled until its openings are moved back to *Pending*.
- **Cancelling a dispatch note**: a draft Delivery Note is deleted; a submitted one must be cancelled in thinkNXG ERP first.

## 4. Assumptions

1. **Q1** The QC stages are *Fabrication* and *Final* only. Incoming goods inspection and in-process checks are not covered.
2. **Q2** One checklist applies to every unit of an opening (the inspection is per opening line, not per piece of a quantity of 10).
3. **Q3** The latest *completed* inspection of an opening and stage decides; an earlier pass does not survive a later failure.
4. **Q4** The Fabrication gate applies to every user, supervisors included. A supervisor can switch it off in settings, not skip it per opening.
5. **Q5** Dispatch is per Sales Order and uses that order's production order. Several dispatch notes per order are normal.
6. **Q6** The Delivery Note is created as a draft with the Sales Order's own item rows; stock, price and tax come from thinkNXG ERP. Submitting it is a normal stock step.
7. **Q7** Only a Submitted Sales Order can be dispatched against.
8. **Q8** "Delivered" is recorded by a person (name of receiver) and is the trigger for installation. The signature is on the printed note; no image of it is stored.
9. **Q9** Handover signatory is typed text; the signed certificate is printed and kept on paper or attached by hand.
10. **Q10** Crew members are Employees (optional) with a role text. Attendance and payroll for the crew are not linked.
11. **Q11** Snags are attached to a job and optionally to an opening. Warranty claims after handover belong to Phase 9.
12. **Q12** Photos can be attached with the normal thinkNXG ERP attachment feature; no special photo field.

## 5. External integration (flagged)

Nothing here sends SMS, email or WhatsApp to the customer, reads a barcode, tracks a vehicle or captures a signature on a tablet. Those would be separate integrations and need your choice of provider or device.

## 6. Data model

| DocType | Purpose |
|---|---|
| NXG QC Template, NXG QC Check | Checklist per stage and product system |
| NXG QC Inspection, NXG QC Result Line | One inspection of one opening, with the copied checks and results |
| NXG Dispatch Note, NXG Dispatch Line | Load, vehicle, driver, link to the Delivery Note |
| NXG Installation Job, NXG Installation Opening, NXG Installation Crew | Site job, per-opening status, crew |
| NXG Snag | Defect with severity and a fix and close trail |
| Settings | *Require Fabrication QC*, *Require Final QC* |

Nothing in thinkNXG ERP core is changed. The Delivery Note is made with thinkNXG ERP's own `make_delivery_note` and then trimmed to the loaded openings.

## 7. Permissions

| Role | Access |
|---|---|
| Quality Inspector | Create and edit QC templates and inspections |
| Store Manager, Production Planner, Project Manager | Create and edit dispatch notes |
| Installation Supervisor, Project Manager | Create and edit installation jobs and snags |
| Production, sales, management, accounts and the other operational roles | Read |

## 8. First-run checklist on a bench

1. `bench --site <site> migrate`, restart. The *Quality* and *Dispatch and Installation* cards appear on the workspace.
2. In **Aluworks Settings > Quality and Delivery**, leave both gates on.
3. Create a **QC Template** for *Fabrication* and one for *Final* (no product system, so they apply to everything). Add a Pass/Fail check and a measurement such as *Diagonal difference*, target 0, tolerance 2 mm.
4. Take a released production order. Move an opening to *Fabrication*, then try to move it to *Glazing*: it must be refused.
5. **Actions > Inspect Opening** (Fabrication). Fail one check, complete: *Failed*. Start another inspection (attempt 2), pass it, complete. Now the opening moves to *Glazing*, then *Ready*.
6. Inspect it at *Final* and pass it.
7. On the Sales Order choose **Aluworks > Dispatch Note**. Set the quantity to part of the order, add a vehicle and driver, **Dispatch**. Open the draft Delivery Note.
8. Try to dispatch an opening that is not Ready: it must be refused. Print the **NXG Dispatch Note**.
9. **Mark Delivered**. Make a second note for the rest.
10. **Aluworks > Installation Job**. Add a crew row, move the openings to *Installed*. Add a snag: the job shows *Snagging*. Fix and close it. **Hand Over**, print the **Handover Certificate**.
11. Open **Dispatch Status** and **Open Snags**.

## 9. Acceptance criteria

- An opening cannot reach Glazing without a passed Fabrication inspection (with the setting on).
- A measurement outside its tolerance fails the inspection; a missing mandatory result blocks completion.
- A completed inspection cannot be changed; rework makes a new, numbered one.
- Dispatch refuses an opening that is not Ready or has no passed final inspection, and never lets the total sent exceed the quantity ordered.
- Dispatch makes a draft Delivery Note with exactly the loaded openings and quantities.
- Installation accepts only fully delivered openings that are on no other open job.
- Handover is refused while an opening is not installed or a snag is open.

## 10. Known limits

- The inspection is per opening, not per unit of a multi-unit opening.
- If a Sales Order item has no linked opening (added by hand), it cannot be dispatched through this screen.
- The Delivery Note mapping relies on thinkNXG ERP's `make_delivery_note`; if your Sales Order uses a warehouse or tax setup that blocks it, the error is shown unchanged.
- No tablet signature capture and no customer notifications (section 5).

## 11. What was checked, and what was not

Checked by the generator's validator against the thinkNXG and thinkNXG ERP v16 source: 4,950 checks, 0 failures.

Unit tests that run without thinkNXG: 311 in total, of which 65 are new for Phase 8 (29 quality rules: measurements, verdicts, template choice, latest status, stage rules; 36 delivery rules: quantities, dispatch problems, installation eligibility, progress, job status, handover, snag steps).

Integration tests written, **not yet run** (they need a bench): 22 scenario tests (QC lifecycle and gate, dispatch including the Delivery Note, partial delivery, installation to handover, snags) and 5 install checks. The Phase 7 test that moves an opening to Glazing now switches the Fabrication gate off first.

Not verified on a bench or in a browser: creating any of these documents, the Delivery Note mapping against a real Sales Order, the form scripts, reports and prints. Please run section 8 and send what fails.
