# thinkNXG Aluworks: Phase 9 - Warranty and service, tax templates, e-invoice readiness (0.9.0)

Phase 8 ends with a handover. Phase 9 covers what follows and what every invoice needs: a warranty for each handed-over opening, service requests checked against it (and invoiced when out of warranty), GCC VAT templates set up per Company, and a country-aware check that an invoice carries the data an e-invoicing scheme asks for.

It does **not** sign, encode, transmit or register any e-invoice. See section 5.

## 1. What you decided

| Question | Your answer |
|---|---|
| Warranty | Per handed-over opening, from a terms template (separate years for frame, glass, hardware, finish, installation) |
| Service | Request with visits, warranty verdict, billable when out of warranty |
| Tax | Per-country VAT templates per Company: Oman 5%, UAE 5%, KSA 15%, Bahrain 10%, plus zero-rated and exempt |
| E-invoicing | A country adapter layer that prepares and checks the data and hands it to your existing e-invoicing apps |

## 2. What it does

1. **Warranty Terms** (for example *Standard 10/5/2/10/1*): years of cover for frame, glass, hardware, finish and installation, for one product system or for all. A system's own terms win over the general ones.
2. **Warranty** (`WTY-00001`): issued automatically for every opening when an installation job is handed over (setting *Issue Warranties at Handover*), or by *Actions > Issue Warranties* on a completed job. It starts on the handover date and gets an end date per part. A cover of *N years* ends the day before the Nth anniversary. It shows *Active*, *Expired* (set daily) or *Void*.
3. **Service Request** (`SRV-00001`): started from a warranty (*Service Request* button). Choose the part affected. The **cover verdict** (*In Warranty* or *Out of Warranty*) comes from that part's end date on the reported date. Out of warranty means chargeable. A manager can change that but must say why. Add visits, resolve (needs work done on a visit), invoice, close.
4. **Chargeable work**: *Create Sales Invoice* makes a draft invoice from the request using the *Item for Chargeable Service* in settings, with the VAT template of the Company's Tax Profile. A chargeable request cannot be closed until it is invoiced or its amount is set to 0.
5. **Tax Profile** (one per Company): country, VAT rate, e-invoice scheme, templates and accounts. **Set Up VAT Templates** creates the *VAT Output* and *VAT Input* accounts under *Duties and Taxes* (when they do not exist), a standard, a zero-rated and an exempt Sales Taxes and Charges Template, and an input VAT Purchase template. It is safe to run again. The standard template becomes the Company default if none exists, and is what new Aluworks quotations use.
6. **E-Invoice Record** (`EIV-00001`): from a Sales Invoice (*Aluworks > E-Invoice*). It gathers seller, buyer, lines, VAT per line and totals into one neutral JSON payload and checks the country's required data. Status is *Ready* or *Not Ready* with the list of what is missing.
7. **Hand over**: a *Ready* record of a submitted invoice can be passed to an e-invoicing app that registered a handler (section 5), or you can send the data yourself and use *Mark as Handed Over* with the reference your app gave. A handed-over invoice cannot be cancelled; issue a credit note.

```mermaid
flowchart LR
    H[Installation job handed over] --> W[Warranty per opening]
    W --> S[Service request]
    S -->|part in cover| F[Free repair]
    S -->|out of cover| C[Chargeable]
    C --> I[Draft Sales Invoice]
    TP[Tax Profile] -->|VAT templates| I
    I --> E[E-Invoice Record]
    E -->|Ready| X[Your e-invoicing app]
    E -->|Not Ready| M[Fix the missing data]
```

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Scheduled: visit scheduled
    Open --> InProgress: start work
    Scheduled --> InProgress
    InProgress --> Resolved: work done recorded
    Open --> Resolved
    Resolved --> Closed: invoiced or no charge
    Resolved --> InProgress: reopened
    Open --> Cancelled
    Scheduled --> Cancelled
```

## 3. Rules in detail

- **Cover dates**: start date plus whole months (years x 12, rounded), minus one day, with month-end clamping (29 February becomes 28 February). A part with 0 years has no cover.
- **Verdict**: *In Warranty* when the reported date is on or before the part's end date and the warranty is not void. A void warranty, a part with no cover, a date after the end, or *Other* (a part outside the terms) is *Out of Warranty*.
- **Charge decision**: automatic from the verdict; changing it needs a written reason.
- **Resolve** needs work done recorded on a visit and a resolution text. **Close** needs the invoice (or amount 0).
- **E-invoice readiness** checks: invoice number, date and currency; a scheme on the Tax Profile; the company's tax number; customer name; invoice lines with description and VAT rate; line totals equal invoice net total; line VAT equals invoice VAT; net plus VAT equals grand total (tolerance 0.05). Tax rows other than *On Net Total* (for example freight as a fixed amount) block readiness, because VAT cannot then be shown per line.

| Scheme | Extra checks |
|---|---|
| UAE PINT AE | Company tax number is 15 digits; company address; a business customer has a 15 digit tax number |
| KSA ZATCA | Company VAT number is 15 digits starting and ending with 3; company address; a business customer has the same kind of number and an address |
| Oman Fawtara | Company tax number present |
| Bahrain | Company tax number present |

These are the checks that can be made from the invoice alone. They are **not** the schemes' own validation rules.

## 4. Assumptions

1. **T1** Standard rates as built: Oman 5%, UAE 5%, KSA 15%, Bahrain 10%. They are editable defaults on the Tax Profile; confirm them and their zero-rated and exempt treatments with your accountant. This is not tax advice.
2. **T2** One Tax Profile per Company, so several countries on one site each get their own profile, templates and accounts.
3. **T3** The VAT accounts are created under the Company's *Duties and Taxes* group with account type *Tax*. If that group does not exist the set-up stops and asks you to create them yourself.
4. **T4** Template titles are *VAT 5%*, *VAT 0% Zero-rated*, *VAT Exempt* and *Input VAT 5%*; thinkNXG ERP adds the company abbreviation. A template with the same title is reused, not changed.
5. **T5** Whether a supply is zero-rated or exempt is a decision for the accountant: Aluworks creates the templates and does not apply them by itself.
6. **W1** The warranty starts on the handover date. A different start date can be typed on the warranty before saving.
7. **W2** A warranty belongs to one opening; a quantity of several identical units shares one warranty.
8. **W3** Parts outside the five covered kinds (*Other*) are not covered automatically.
9. **W4** If no warranty terms exist at handover, the handover stands and a message says so; create terms and use *Issue Warranties*.
10. **S1** A service request is raised against a warranty, so an opening handed over before Phase 9 needs its warranty issued first.
11. **S2** Technician is typed text; attendance, payroll and stock issue for parts are not linked. *Parts used* is a note.
12. **S3** The service invoice has one line with the charge amount. Item rate, income account and cost centre come from thinkNXG ERP's Item defaults.
13. **E1** The customer is a business when its thinkNXG ERP *Customer Type* is *Company*.

## 5. External integration (flagged)

Nothing here talks to a tax authority, a Peppol access point, an e-invoicing provider or your Oman Fawtara and E-Invoice Hub apps. I did not call any of their functions, because I do not know their APIs.

The hand-over works through one extension point. Another app registers a function in its own `hooks.py`:

```python
nxg_einvoice_handlers = ["your_app.path.to.function"]
```

and the function takes `(payload, record_name)` and returns a reference string, or a dict with a `reference` key. With one handler registered, *Hand Over* calls it; with several, you choose. With none, use *Mark as Handed Over*. To connect your Fawtara or E-Invoice Hub app, a small wrapper in that app maps the payload to its own invoice format; it needs your decision on which app handles which country, and it needs a bench to test against those apps.

The payload has the invoice number, issue date, currency and type code (380 invoice, 381 credit note), seller, buyer, lines (quantity, unit price, net, VAT rate, VAT amount), a VAT summary by rate, and totals.

## 6. Data model

| DocType | Purpose |
|---|---|
| NXG Warranty Terms | Years of cover per part |
| NXG Warranty | One per opening, with end dates and status |
| NXG Service Request, NXG Service Visit | The complaint, verdict, visits and charge |
| NXG Tax Profile | Per Company VAT set-up and e-invoice scheme |
| NXG EInvoice Record | Payload and readiness of one Sales Invoice |
| Custom Field | `Sales Invoice.nxg_service_request` (a link only) |
| Settings | *Issue Warranties at Handover*, *Item for Chargeable Service* |

Hooks: Sales Invoice cancel (refuses a handed-over invoice, removes an unsent record); a daily job expires warranties. The quotation's default tax template now prefers the Tax Profile's standard template. The Sales Invoice gets an *Aluworks > E-Invoice* button.

## 7. Permissions

| Role | Access |
|---|---|
| Project Manager, Installation Supervisor, Sales Manager | Warranty terms and warranties |
| Service Engineer, Installation Supervisor, Project Manager, Sales Manager | Service requests |
| Accounts Manager | Tax Profile and set-up, e-invoice records |
| Accounts User | E-invoice records |
| Others | Read |

## 8. First-run checklist on a bench

1. `bench --site <site> migrate`, restart. The *Warranty and Service* and *Tax and E-Invoicing* cards appear.
2. **Tax Profile**: create one for your Company (country fills from the Company), save, choose **Set Up VAT Templates**. Check the two new accounts and the four templates. Open a new Aluworks quotation: its tax template should be the standard VAT one.
3. In **Aluworks Settings > Warranty and Service**, choose the *Item for Chargeable Service* (a non-stock service Item).
4. Create **Warranty Terms** (10 / 5 / 2 / 10 / 1 years).
5. Hand over an installation job (Phase 8). A warranty appears for each opening. Print the **NXG Warranty Certificate**.
6. On the warranty, **Service Request** for *Glass*: the verdict is *In Warranty*. Schedule a visit, record the work in the visit table, **Resolve**, **Close**.
7. Make a request dated after the hardware end date: it is *Out of Warranty* and chargeable. Enter an amount, resolve, **Create Sales Invoice**, then close.
8. Try to un-tick *Chargeable*: it must ask for a reason.
9. Put your company tax number on the Company. Make a Sales Invoice with the VAT template, **Aluworks > E-Invoice**. Check the status and the data. Remove the tax number and check again: *Not Ready*.
10. Submit the invoice, **Mark as Handed Over** with a reference. Try to cancel the invoice: it must be refused.
11. Open **Warranty Expiry**, **Service Requests** and **E-Invoice Status**.

## 9. Acceptance criteria

- Every handed-over opening gets one warranty with an end date per part; issuing twice makes no duplicates.
- The verdict follows the part's end date to the day; a void warranty is never in cover.
- A charge that differs from the verdict needs a reason; a chargeable request cannot close un-invoiced.
- Setting up a Company twice creates no second set of accounts or templates.
- A Not Ready invoice cannot be handed over; a handed-over invoice cannot be cancelled.
- Line VAT and totals in the payload agree with the Sales Invoice.

## 10. Known limits

- The e-invoice checks are partial and the payload is not any scheme's file format (section 5).
- A Sales Invoice with fixed-amount or previous-row tax is marked Not Ready.
- VAT on a service invoice uses the Tax Profile's standard template; zero-rated or exempt supplies must be changed by hand.
- No customer notification of warranty expiry or visits.
- Kuwait and Qatar have no VAT and are not set up.

## 11. What was checked, and what was not

Checked by the generator's validator against the thinkNXG and thinkNXG ERP v16 source: 5,703 checks, 0 failures.

Unit tests that run without thinkNXG: 379 in total, 68 new for Phase 9 (33 warranty and service rules, 9 tax rules, 26 e-invoice rules).

Integration tests written, **not yet run** (they need a bench): 24 scenario tests (warranty issue and expiry, service verdicts, charge, invoice, tax set-up, e-invoice preparation, hand-over and cancellation) and 6 install checks.

Not verified on a bench or in a browser: creating accounts and templates in a real chart of accounts, the draft Sales Invoice, reading Sales Invoice fields for the payload, the form scripts, reports and the print. The Phase 8 hand-over now also issues warranties; that link has not run either. Please run section 8 and send what fails.
