# thinkNXG Aluworks

**Windows, Doors, Facades & Manufacturing Management System** - an industry ERP for aluminium, uPVC and
wooden windows and doors, built on thinkNXG Framework v16 and thinkNXG ERP v16 (thinkNXG ERP).

Status: **1.0.4 - complete (Phase 10: dashboards, opening trace, go-live check, handover)** on top of Phase 9 (Warranty and service, tax templates and e-invoice readiness), Phase 8 (Quality control, dispatch and installation), Phase 7 (Production planning and cutting), Phase 6 (Procurement and stock planning), Phase 5 (Quotation and sales conversion), Phase 4 (Estimation, BOQ and costing), Phase 3.1 (interactive drawing
editor), Phase 3 (Product Library & Configurator), Phase 2 (CRM, site survey) and Phase 1 (foundation, product masters). See
`docs/PHASE1_ARCHITECTURE.md`, `docs/PHASE2_CRM_SURVEY.md`, `docs/PHASE3_CONFIGURATOR.md`, `docs/PHASE3_1_DRAWING_EDITOR.md`,
`docs/PHASE4_ESTIMATION.md`, `docs/PHASE5_QUOTATION.md`, `docs/PHASE6_PROCUREMENT.md`, `docs/PHASE7_PRODUCTION.md`, `docs/PHASE8_QUALITY_DISPATCH_INSTALL.md` and `docs/PHASE9_WARRANTY_TAX_EINVOICE.md`, `docs/PHASE10_DASHBOARDS_GOLIVE.md`,
`docs/USER_MANUAL.md`, `docs/PERMISSIONS.md` and `CHANGELOG.md`. All ten phases are implemented.

## Requirements

- thinkNXG Framework `version-16` and thinkNXG ERP `version-16` (Python 3.14, Node >= 24, MariaDB, Redis)
- bench CLI

## Install

```bash
# 1. a v16 bench (skip if you already have one)
bench init --frappe-branch version-16 --python python3.14 frappe-bench
cd frappe-bench

# 2. thinkNXG ERP v16
bench get-app --branch version-16 erpnext

# 3. thinkNXG Aluworks (from the git repo, or from a local folder)
bench get-app thinknxg_aluworks <your-git-url-or-local-path>

# 4. a site, then install apps in order
bench new-site aluworks.localhost --admin-password admin
bench --site aluworks.localhost install-app erpnext
bench --site aluworks.localhost install-app thinknxg_aluworks

# 5. optional demo masters (clearly labelled SAMPLE-*)
bench --site aluworks.localhost execute thinknxg_aluworks.setup.sample_data.load_sample_masters

# 6. build assets and start
bench build --app thinknxg_aluworks
bench start
```

Developer mode (`bench set-config -g developer_mode 1`) is needed only if you want to edit DocTypes.

## Upgrade / migrate

```bash
bench --site aluworks.localhost migrate
```
`after_migrate` re-creates any missing roles / item groups idempotently.

## Tests

```bash
# framework-free unit tests (also run by tools/validate_app.py)
python3 -m unittest discover -s thinknxg_aluworks/tests -t . -p "test_[!f]*.py"

# integration tests on a bench
bench --site aluworks.localhost set-config allow_tests true
bench --site aluworks.localhost run-tests --app thinknxg_aluworks
```

## Repository layout

See `docs/PHASE1_ARCHITECTURE.md` section 6, `docs/PHASE2_CRM_SURVEY.md` and `docs/PHASE3_CONFIGURATOR.md`.
