# BOQ, material procurement and project budget (releases 1.11 to 1.15)

## What it adds

Requirement, BOQ, review, approval, Material Request, order, receipt and budget monitoring, in one line:

Enquiry > Estimate > Sales Order > **Material Requirement** (shortage after stock) > **NXG Project BOQ** > review > approval > **Material Request** > Purchase Order > Purchase Receipt > **NXG Project Budget** (committed and actual) > **reports and dashboard**.

| Release | What |
|---|---|
| 1.11.0 | NXG Project BOQ: fetch the shortage, manual items, additional quantity, rates, refresh review, Project link |
| 1.12.0 | Review and approval, Revise, Create Material Request, procurement tracking |
| 1.13.0 / 1.13.1 | NXG Budget Head, NXG Project Budget, budget from the BOQ and from the estimate cost breakdown |
| 1.14.0 | Committed and actual cost, warnings, Purchase Order check |
| 1.15.0 | Reports, dashboard cards and charts, print formats |

## Rules the app enforces

- A Material Requirement sits in one open BOQ only. Once it does, its own *Request Shortage* is blocked; Material Requests for it come from the BOQ.
- The shortage is read from the requirement, never typed on the BOQ. Only `shortage - already requested` is fetched.
- A BOQ is frozen after review. *Revise* (reason required) reopens an approved BOQ or budget as a Draft and logs it. A BOQ with live Material Requests cannot be revised or cancelled.
- A Material Request tied to a BOQ cannot take more than the BOQ quantity, and only from an approved BOQ. Cancelled or stopped requests give their quantity back.
- Counters (requested, ordered, received, committed, actual) are recomputed from the documents every time, never added to.
- One open budget per Project.
- Committed and actual cost: Materials are read from open Purchase Order balances and from Purchase Receipt value; other heads from their Expense Account on the Project. A Material Request is never counted as cost.

## Roles

| Step | Who |
|---|---|
| Prepare BOQ | Design Engineer, Project Manager, Purchase Manager, Management User |
| Send BOQ for approval | Project Manager, Management User |
| Approve BOQ | Management User; a Purchase Manager up to *BOQ Amount a Purchase Manager May Approve* (Aluworks Settings) |
| Create Material Request | Purchase Manager, Management User |
| Prepare budget | Project Manager, Costing Manager, Accounts User, Management User |
| Send budget for approval | Accounts User, Management User |
| Approve budget | Management User |
| Submit a Purchase Order over a Blocked budget head | Management User, Accounts Manager |

thinkNXG Administrator and System Manager can do every step. Exact DocType rights are in `PERMISSIONS.md`.

## Deploying

1. Back up the site.
2. Pull the `Impact` branch of the app and run `bench --site <site> migrate`. It adds the DocTypes, two Custom Fields (Material Request `nxg_boq`, Material Request Item `nxg_boq_item`), three reports' worth of records, number cards, charts, print formats and the hooks for Material Request, Purchase Order, Purchase Receipt, Purchase Invoice and Journal Entry. thinkNXG ERP itself is not changed.
3. Restart the bench so the scheduler picks up the daily cost refresh.
4. Settings: in NXG Aluworks Settings set *Default Warehouse for Planning* and, if a Purchase Manager may approve small BOQs, *BOQ Amount a Purchase Manager May Approve*.
5. Budget Heads: Materials is created on first use. For every service head (Labour, Installation, Transport) set its **Expense Account** if you want actual cost from the ledger, and post those costs with the **Project** filled in.
6. Give the users their roles.

## Checking it on a staging site (do this before relying on actual cost)

1. Take a Sales Order with an approved estimate. Create and plan its Material Requirement, then **Create BOQ**.
2. Review, approve, **Create Material Request**; submit it and make a Purchase Order from it. The row should show *Ordered*.
3. Receive part of the order with a Purchase Receipt. The row shows *Partially Procured*.
4. Create the budget from the BOQ and approve it. Committed should equal the unreceived value and Actual the received value. **Open the Stock Ledger and General Ledger once** to confirm that stock receipts do not post to an expense account (Actual is read from received value, not from the ledger, for Materials).
5. Post a service cost (a Purchase Invoice or Journal Entry on the head's account and the Project). The head's Actual rises.
6. Try a Purchase Order over a head with *Block* set.

## Known limits

- Materials actual cost is the received value; landed cost and later price differences on the invoice are not added.
- A budget is generated from the BOQ (what is left to buy), not from the estimate's total material cost.
- No email is sent when a BOQ or budget is approved.
- Number Cards cannot count budget lines; use the Budget vs Actual report with *only lines at or over the warning level*.
- The automated tests set Purchase Order and Receipt state directly in the database, because a real submit commits and leaks into other tests; the real submit path is covered by the staging check above.
- The UAE demo data does not yet include a BOQ or budget.

## Tests

Pure rules: `tests/test_boq_rules.py`, `tests/test_budget_rules.py`. Integration (on a test site): the `NXG Project BOQ` test class, which also covers the budget, cost monitoring, reports, print formats and the end-to-end chain.
