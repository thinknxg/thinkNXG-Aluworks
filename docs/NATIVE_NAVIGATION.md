# thinkNXG ERP documents inside Aluworks (1.28.0)

Aluworks shows the thinkNXG ERP documents each business function needs in the module that uses them, and keeps people inside the Aluworks app when they open one.

## One primary document per function

Where Aluworks has its own document for a function, the thinkNXG ERP document of the same function has no menu entry. It stays reachable from the Aluworks document's Connections panel and from every link to it.

| Function | Primary (menu entry) | thinkNXG ERP document (no menu entry) |
|---|---|---|
| Quotation | NXG Quotation | Quotation |
| Enquiry and lead handling | NXG Enquiry | Lead, Opportunity, Prospect |
| Dispatch | NXG Dispatch Note | Delivery Note |
| Quality inspection | NXG QC Inspection | Quality Inspection, Quality Inspection Template |
| Production | NXG Production Order | Work Order, Job Card, Production Plan, Workstation, Operation, Routing |
| Warranty and service | NXG Warranty, NXG Service Request | Warranty Claim, Issue |

Documents with no Aluworks equivalent are listed in their module, in a section of their own: Procurement (Supplier, Material Request, Request for Quotation, Supplier Quotation, Purchase Order, Purchase Receipt, Purchase Invoice; Warehouse, Stock Entry, Stock Reconciliation, Stock Reservation Entry, Serial No, Batch; stock and purchasing reports), Quotation (Sales Order, terms and payment terms, lost reasons, selling reports), Production (BOM), Delivery (Pick List, Shipment, Delivery Trip), Service (Maintenance Schedule and Visit), Quality (Non Conformance), CRM (Customer, Contact, Address), Product Engineering (Item, Item Group, Brand, UOM, Price List, Item Price), Foundation (Project, Task, Timesheet, Company, Cost Center) and Tax (Sales Invoice, Payment Entry, Journal Entry, Account, tax templates and rules, accounting reports). Aluworks has no separate Inventory or Accounts module, so inventory documents sit with Procurement and accounting documents with Aluworks Tax. The list is `config/native_navigation.py`; the same list drives the sidebars, the workspace cards and the tests, and each document appears once.

The workspace has a shortcut for the thinkNXG ERP documents used most (material requests through purchase invoices, sales orders, sales invoices, stock entries).

## Links between documents

| thinkNXG ERP document | Aluworks link | Set by |
|---|---|---|
| Request for Quotation, Supplier Quotation, Purchase Order, Purchase Receipt, Purchase Invoice | NXG BOQ, NXG Requirement | read from the document each was made from (item rows); left empty if its rows come from more than one BOQ |
| Quotation, Sales Order | NXG Estimate (besides NXG Quotation and NXG Enquiry, as before) | the Aluworks quotation |
| Work Order | NXG Production Order (typed in), NXG Opening, NXG Configuration | opening and configuration from the sales order row it builds |
| Material Request, Stock Entry, Sales Invoice | as before | as before |

Connections panels show both directions: the Aluworks documents on Sales Order, Project, Customer, Delivery Note, Sales Invoice and the others, and the thinkNXG ERP documents on NXG Project BOQ, Material Requirement, Production Order, Estimate and Enquiry. No document is created for the link; the existing thinkNXG ERP "Create" buttons do that.

## Staying in Aluworks

A thinkNXG ERP document that an Aluworks module lists belongs to that module's sidebar, so opening it keeps the Aluworks sidebar. For the documents above that have no menu entry, and for any other document opened from an Aluworks screen, `public/js/thinknxg_brand.js` keeps the Aluworks sidebar on screen. Choosing another app from the dock or apps screen still switches.

## Names

The desk, login pages, Help menu, e-mail footer and browser title show thinkNXG and thinkNXG ERP instead of thinkNXG and thinkNXG ERP. Package, DocType and table names are not renamed. Values a site set itself are never overwritten.
