# UAE demonstration dataset

A realistic, fully connected dataset for **Gulf Glass and Aluminium LLC**, a fictional Dubai fabricator (Al Quoz). Everything is in AED with 5% VAT. Every company, person, plate and tax registration number is fictional.

## What it contains

Ten projects, each at a different point of the lifecycle, so every list, report and dashboard has something to show:

| Project | Customer | Where it stands |
|---|---|---|
| Al Reem Tower 3 - Apartment Fenestration | Al Reem Developments LLC (Abu Dhabi) | Complete: handed over, warranties active, one service request resolved |
| Marina Heights Podium and Retail Units | Marina Heights Real Estate LLC (Dubai) | Installed, in snagging, one snag open, 10% retention unpaid |
| JVC Townhouse Community Phase 2 | Gulf Horizon Contracting LLC (Dubai) | Handed over, warranties active, fully paid |
| Sharjah Logistics Park Admin Building | Sharjah Logistics Park FZE | Delivered, installation in progress |
| Business Bay Flagship Retail Fit-out | Emirates Retail Holdings LLC (Dubai) | In fabrication, material shortage bought through PO and receipt |
| Ajman Future Schools Science Wing | Ajman Future Schools LLC | Quotation issued, waiting for the customer |
| Al Marjan Bay Resort Villas | Ras Al Khaimah Bay Resort and Spa LLC | Quotation waiting for approval (discount above the limit) |
| Fujairah Medical Centre Extension | Fujairah Medical Centre LLC | Survey done, configurations approved, estimate costed |
| Dubai Hills Villa Renovation | Palm Crest Properties LLC | New enquiry with follow-ups, survey pending |
| Marina Heights Sky Lounge Glazing | Marina Heights Real Estate LLC | Quoted and lost on price |

Master data: five aluminium systems (S100 sliding window, C60 casement window, SD150 sliding door, SF50 shopfront framing, H70 hinged door) with series limits, 21 profiles, 12 hardware items, 7 glass specifications (clear, tinted, tempered, laminated, double-glazed, Low-E, reflective), 6 colour finishes, 6 installation materials, calculation rules for every system and panel type, two extra shopfront layouts, an AED cost sheet (10% overhead, 25% margin, 7% glass wastage), three QC templates, two warranty terms, five suppliers, nine customers with TRNs and addresses, opening stock, and the UAE VAT 5% templates.

Transactions created by the application's own services: 10 enquiries, follow-ups, 9 site surveys with customer approval, 26 project openings (271 units), approved configurations, estimates, quotations with line discounts, approval requests, 5 Sales Orders, advance payments, material requirements with stock reservation, Material Requests, Purchase Orders, Purchase Receipts, Purchase Invoices and supplier payments, cutting plans with offcuts and glass sheet plans, production orders with stage tracking, QC inspections (including a failed one reworked and re-inspected), dispatch notes with Delivery Notes, Sales Invoices and Payment Entries, installation jobs, snags, handover with customer signatory, warranties per opening and a service request with a recorded visit.

## Load it

**From the desk:** open Aluworks Settings and choose **Demo > Load Demo Data** (System Manager or thinkNXG Administrator). It checks that the demo company exists and the data is not already there, then runs as a background job on the `long` queue, so a worker must be running. Progress appears as alerts and the form headline; the button disappears once the data is loaded.

**From the command line:**

On a **new site** with thinkNXG ERP installed and the setup wizard completed for a UAE company in AED named `Gulf Glass and Aluminium LLC` (abbreviation GGA, country United Arab Emirates, currency AED):

```bash
bench --site yoursite install-app thinknxg_aluworks
bench --site yoursite execute thinknxg_aluworks.demo.loader.load_demo
bench --site yoursite execute thinknxg_aluworks.demo.validate.run
```

The load takes a few minutes. It stops with a message when the demo is already there, so it is safe to run twice. Use a **demonstration site only**: it creates users, a company configuration and accounting documents dated through 2026. To start again, create a fresh site.

## Remove it

Open Aluworks Settings and choose **Demo > Remove Demo Data** (the button replaces Load Demo Data once the data is present). It runs as a background job and:

* cancels, then deletes, every payment, invoice, delivery note, purchase document, stock entry, sales order, quotation and stock reconciliation of Gulf Glass and Aluminium LLC, and the ledger entries they leave behind;
* deletes the thinkNXG enquiries, surveys, openings, configurations, estimates, quotations, requirements, production orders, cutting plans, inspections, dispatch notes, installation jobs, snags, warranties and service requests of that company;
* deletes the demo customers, suppliers, items, product masters, calculation rules, cost sheet, QC templates, warranty terms and the 17 demo users.

The company, its chart of accounts, tax setup and fiscal years stay, so the demo can be loaded again. Nothing belonging to other companies is touched, but **everything in the demo company is removed**, so never use it on a company that holds real data. It cannot be undone, and a worker must be running on the `long` queue (and the `default` queue for the follow-up jobs the cancellations create).

## Sign in

All demo users share the password `Demo@2026#Gga`. Change it before the site is reachable from outside your network.

| User | Name | Role |
|---|---|---|
| layla.hassan@example.com | Layla Hassan | Sales Executive |
| omar.alfarsi@example.com | Omar Al Farsi | Sales Manager (approves quotations) |
| rashid.khan@example.com | Rashid Khan | Survey Engineer |
| maria.santos@example.com | Maria Santos | Design Engineer |
| faisal.mahmood@example.com | Faisal Mahmood | Estimation Engineer |
| priya.nair@example.com | Priya Nair | Costing Manager (approves estimates) |
| khalid.almazrouei@example.com | Khalid Al Mazrouei | Purchase Manager |
| joseph.mathew@example.com | Joseph Mathew | Store Manager |
| ahmed.siddiqui@example.com | Ahmed Siddiqui | Production Planner |
| ravi.kumar@example.com | Ravi Kumar | Production Supervisor |
| sanjay.patel@example.com | Sanjay Patel | Machine Operator |
| noura.alketbi@example.com | Noura Al Ketbi | Quality Inspector |
| mohammed.yusuf@example.com | Mohammed Yusuf | Installation Supervisor |
| danilo.reyes@example.com | Danilo Reyes | Service Engineer |
| sara.alhammadi@example.com | Sara Al Hammadi | Project Manager |
| anitha.joseph@example.com | Anitha Joseph | Accounts Manager |
| hamad.alnuaimi@example.com | Hamad Al Nuaimi | Management User |

The built-in `Administrator` account sees everything.

## Suggested demo path

1. **Aluworks > Enquiry**: filter by status to see the pipeline (Won, Quoted, Survey Done, Survey Pending, Lost).
2. Open the Al Reem enquiry and follow its links: survey, openings, configuration (open the elevation drawing), estimate, quotation, Sales Order.
3. Open the Al Reem **Production Order**: every opening is Ready, with its fabrication and final inspections. The first opening shows a failed inspection and its re-inspection.
4. Open the Marina Heights **Installation Job**: status Snagging with an open Major snag.
5. Open the Al Reem **Warranty** list (per opening, 10-year frame, 5-year glass) and the resolved **Service Request**.
6. Open the Al Marjan quotation: it is held for approval. Sign in as Omar Al Farsi to approve and issue it.
7. Open the Business Bay Material Requirement: shortage, Material Request, Purchase Orders to three suppliers.
8. Run the **Opening Trace** report on any Al Reem opening for the whole chain, and the dashboards on the Aluworks workspace.

## How it is built, and what to know

* The loader calls the same services and APIs the screens use, as the user who would do each step, in date order across all projects. A simulated clock gives every document a realistic date, and Version history, comments and approvals carry those dates.
* Document numbers: thinkNXG ERP 16 draws `format:` numbers from one shared counter, so enquiry, quotation and opening numbers rise together across the site and are not consecutive per document type.
* Quotation totals (line sum, discount, 5% VAT, grand total) are verified by the validator. The ERP Quotation can differ from the thinkNXG Quotation by up to AED 0.11 on a discounted quotation because the ERP spreads the discount line by line.
* Profile stock is held in bars (Nos) and reservations are fractions of a bar, so the load switches the `Nos` unit to allow fractions on the demo site.
* Prices are illustrative market-level figures, not a supplier catalogue. Amounts are modest because quantities are samples of typical projects.
* No external system is involved: there is no CAD, CNC, bank or tax-authority connection, and e-invoice records, if you prepare them, stay on the site.

## Checks

`thinknxg_aluworks.demo.validate.run` verifies that every quotation reconciles (lines, discount, 5% VAT, grand total), that Sales Orders and ERP Quotations agree, that every Sales Invoice carries 5% VAT and its payments reconcile, that the general ledger balances, that no item has negative stock, that cross-references resolve and that the lifecycle has the expected shape (5 won, 1 lost, 1 awaiting approval, open snag, failed and passed inspections).
