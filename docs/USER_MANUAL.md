# thinkNXG Aluworks - User manual

Open **thinkNXG Aluworks** from the desk. The top of the workspace shows live counts and charts; below are shortcuts and cards for each area.

## The flow in one page

Enquiry -> Site Survey -> Project Openings -> Configuration (approved) -> Estimate/Cost Sheet -> Quotation -> Sales Order -> Material Requirement -> Production Order (cutting, assembly, glazing, ready) -> QC Inspections -> Dispatch Note -> Installation Job (snags, handover) -> Warranty -> Service Request.

Press **Trace** on any Project Opening to see where it is. Use the report **NXG Opening Trace** for a whole enquiry or sales order.

## By role

| Role | Does this |
|---|---|
| Sales Executive / Sales Manager | Enquiries, quotations, follow-up, approval of discounts by value |
| Surveyor | Site surveys and measurements per opening |
| Design Engineer | Configurations, drawings, approval of a configuration |
| Costing Manager | Cost sheets (submit), rates; read-only for others |
| Estimator | Estimates and BOQ |
| Procurement Officer | Material requirements, purchase requests, stock checks |
| Production Planner / Supervisor | Production orders, cutting plans, stage moves |
| Machine Operator | Opening stage updates on the shop floor |
| Quality Inspector | QC templates and inspections (pass or fail per opening) |
| Store / Dispatch | Dispatch notes against the sales order |
| Installation Supervisor | Installation jobs, snags, handover certificate |
| Service Engineer | Service requests, visits, warranty check |
| Project Manager | Cross-area view, trace |
| Management User | Dashboard, reports, Go-Live Check |
| Accounts Manager | Tax profile, e-invoice records |
| thinkNXG Administrator | Settings, masters, users |

Exact rights per DocType: see `PERMISSIONS.md`.

## Daily tasks

**Quote a job.** Create the enquiry, add openings, approve each configuration, submit a cost sheet, create the quotation from the estimate, issue it, then convert to a Sales Order when accepted.

**Produce.** Create the production order from the Sales Order, release it, print the cutting plan, move each opening through Cutting, Assembly, Glazing, Ready. If QC gates are on, the opening cannot pass Glazing without a passed fabrication inspection, nor be dispatched without a passed final inspection.

**Deliver and install.** Make a dispatch note for the openings loaded; mark Dispatched, then Delivered. Create the installation job, log snags with severity, close them, issue the handover certificate. With auto-issue on, the warranty is created at handover.

**After sales.** Raise a service request against a warranty; the app says whether the visit is covered and, if not, can raise a draft chargeable invoice.

## BOQ, purchasing and project budget

**Create the BOQ.** Plan the Material Requirement of the Sales Order, then press **Create BOQ** on it (or **Get Materials** inside a BOQ). Only the shortage not yet requested is fetched. Add extra items or an **Additional Qty** for wastage and spares. Rates come from the Item (last purchase, valuation, buying price, cost sheet); a rate you type is kept and marked Manual. **Refresh Shortage** shows what changed in the requirements and applies only the lines you tick.

**Approve.** Send for Review, then for Approval; a Management User approves (a Purchase Manager can approve small BOQs up to the limit in Aluworks Settings). Every item needs a rate. Rows freeze after review; use **Revise** with a reason to change an approved BOQ. Approval buttons are standard Workflow actions in the form toolbar (see APPROVAL_WORKFLOWS.md); Reject and Revise ask for a reason first.

**Buy.** On an approved BOQ press **Create Material Request**. A second click makes nothing; a cancelled request gives its quantity back. The BOQ shows requested, ordered and received quantities per row and moves to Material Request Created, Partially Procured and Completed by itself.

**Budget.** On an approved BOQ press **Create Budget**. It has a Materials line per item group from the BOQ and lines for fabrication, labour, installation, transport, overhead and contingency from the estimate. Add other lines by hand, send for review and approval (Accounts User, then Management User). **Update from BOQ** refreshes the BOQ and estimate lines of an editable budget and keeps your manual lines.

**Watch cost.** An approved budget shows Committed, Actual, Balance and % Used per line. Committed is the unreceived part of open Purchase Orders; Actual is the value received, and for service heads the cost posted to the head's Expense Account on the Project. Lines at or over the warning level are flagged. A Purchase Order that would take a head over budget shows a warning, or is blocked unless a Management User or Accounts Manager submits it, as the budget is set. **Refresh Costs** recalculates on demand.

**Reports and print.** NXG BOQ Procurement Status and NXG Budget vs Actual (Procurement section); print formats NXG Project BOQ and NXG Project Budget; four cards and two charts on the workspace.

## Setting up a site (go-live)

1. Create Companies and Warehouses in thinkNXG ERP; create an NXG Tax Profile per Company and run Set Up VAT Templates (Oman, UAE, KSA, Bahrain defaults; confirm rates with your accountant).
2. Load masters: product systems, profiles, hardware, glass, colours, layouts, calculation rules. Use **Data Import** (Download Template) for bulk lists. Link each profile, hardware and glass record to a stock Item.
3. Load opening stock with thinkNXG ERP **Stock Reconciliation**.
4. Create QC templates, warranty terms, the service Item, and set them in Aluworks Settings.
5. Create users and assign roles.
6. Run **NXG Go-Live Check** until there are no Fails (read each Warn).

## Reports

NXG Opening Trace, NXG Go-Live Check, NXG Warranty Expiry, NXG Service Requests, NXG E-Invoice Status, plus the reports of earlier phases listed on the workspace.

## E-invoicing

The app checks readiness and builds a country payload. It does not transmit to any tax authority; a handler hook (`nxg_einvoice_handlers`) lets your own app do that.
