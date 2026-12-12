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

## Setting up a site (go-live)

1. Create Companies and Warehouses in thinkNXG ERP; create an NXG Tax Profile per Company and run Set Up VAT Templates (Oman, UAE, KSA, Bahrain defaults; confirm rates with your accountant).
2. Load masters: product systems, profiles, hardware, glass, colours, layouts, calculation rules. Use **Data Import** (Download Template) for bulk lists. Link each profile, hardware and glass record to a stock Item.
3. Load opening stock with thinkNXG ERP **Stock Reconciliation**.
4. Create QC templates, warranty terms, the service Item, and set them in Aluworks Settings.
5. Create users and assign roles.
6. Run **NXG Go-Live Check** until there are no Fails (read each Warn).

**Descriptions and Create Quotation.** Type a Description for each opening on the Estimate; it prints on the Estimate Sheet and the BOQ and starts the quotation line. Edit it in the quotation's Openings table if the customer text should differ. On an approved estimate choose Create Quotation; if one already exists you are asked before another is made.

## Reports

NXG Opening Trace, NXG Go-Live Check, NXG Warranty Expiry, NXG Service Requests, NXG E-Invoice Status, plus the reports of earlier phases listed on the workspace.

## E-invoicing

The app checks readiness and builds a country payload. It does not transmit to any tax authority; a handler hook (`nxg_einvoice_handlers`) lets your own app do that.
