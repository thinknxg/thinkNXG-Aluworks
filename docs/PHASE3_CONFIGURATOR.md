# thinkNXG Aluworks - Phase 3 (Product Library & Configurator)

*Delivered as `thinknxg_aluworks` 0.3.0 on top of the approved Phases 1 and 2. Phases 4-10 are not started.*

## 0. Status, decisions and assumptions

**Verified.** `tools/validate_app.py`: 2,054 static checks against `frappe` and `erpnext` `version-16`, 0 failures. 74 framework-free unit tests pass (21 new). The configuration and rule controllers were run against a stubbed `frappe`.

**Not yet run.** The 21 new integration tests (61 in total), the desk forms, the live preview, the new report and the print format have **not** been run on a live bench. Run section 10 first; treat any failure as a Phase 3 defect.

**Your decisions (7 Dec 2026).** Layout templates with a panel grid; own safe AST formula evaluator (no `eval`); a configuration produces resolved components **without costs**; preview is an SVG elevation plus geometry JSON. Phase 2 answers also hold: Sales Executives see all enquiries, status stays a Select, survey series limits only warn.

**Assumptions (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| C1 | A configuration belongs to **one Project Opening** (which already has a `quantity`). Identical openings share it; BOQ multiplies by quantity in Phase 4. | High |
| C2 | **Frame face and mullion face widths live on the Layout Template**, not on the series. Real frames differ per series; use rule constants for exact deductions. They drive the elevation and the `FRAME`/`MULLION` variables. | Medium - could move to Product Series |
| C3 | One `mullion_face_mm` applies to both vertical mullions and horizontal transoms. Vertical mullions run the full clear height, transoms the full clear width. | Medium - T-junction layouts need a later model |
| C4 | Panel width/height you set are the **panel (glass-sight) cell sizes** between members; unset ones share the remainder equally. | Low |
| C5 | Hardware is chosen by **type (or code) + finish + technology**, quantity from the rule formula. The Phase 1 `usage_basis` field is informational. | Medium |
| C6 | Profile resolution is by **role (or code) + series + finish**: exact finish, then finish-independent, then any (with a warning). | Medium |
| C7 | Unresolved components (no catalogue match, no glass chosen) do **not** block saving; they keep the configuration in *Draft* and block *Approve*. Formula errors and size-limit breaches **do** block saving. | Medium |
| C8 | Approved configurations are **locked**; changes are a new version. | Low |
| C9 | The three engines share one pipeline. Phase 3 differences: **uPVC** adds steel reinforcement for profiles that require it; **wood** rounds cut lengths up to a rule constant; **aluminium** has an empty hook. Weld and cut allowances are formula data, not code. | Medium |

## 1. Business requirements

| Need | How Phase 3 meets it |
|---|---|
| One library for windows, doors and facades | `NXG Layout Template` grid (fixed, casement, tilt-and-turn, top-hung, sliding, door leaves, louver) |
| Cutting formulas the business owns | `NXG Calculation Rule` with constants and formula lines per system, optionally per series |
| Engineering-grade size checks | Series min/max enforced at configuration; glass weight versus series and hardware ratings warned |
| Show the customer and shop floor the layout | Live SVG elevation with panel numbers and opening symbols |
| Link survey to design | Opening to Configuration to resolved components; opening carries the approved configuration |
| Configure 100 identical openings fast | *Configure All Openings* on the Enquiry (queued above 50) |

## 2. Functional specification

**Layout Template.** Columns x rows grid (max 8 x 6), one panel type per cell, frame and mullion face widths, technology (All/Aluminium/uPVC/Wood). Seeded with 13 generic templates (fixed, casements, tilt-and-turn, 2 and 3 panel sliding, fixed-top casement, door leaves, double door, sliding door). The form shows a drawing.

**Calculation Rule.** One enabled rule per *(system, series or all, applies-to)*. A series rule replaces the system rule for the same element. *Applies to*: Frame, Vertical Mullion, Horizontal Transom, Any Panel, or a specific panel type (Any Panel and the type-specific rule both apply). Each line produces a **Profile** (role or code, length), **Glass** (width and height, default panel size), **Hardware** (type or code) or **Accessory** (an Item) with a quantity formula and optional *Only If* condition. Constants are named numbers (overlap, deductions).

**Formula language.** Numbers, variables, `+ - * / // % **`, comparisons, `and or not`, `x if c else y`, and `min max abs ceil floor round sqrt`. Variables: `W H` overall, `CW CH` clear inside the frame, `PW PH` panel, `FRAME MULLION`, `COLS ROWS PANELS`, `PANEL_NO PANEL_ROW PANEL_COL`, plus the rule's constants. Everything else (attributes, strings, subscripts, other calls) is rejected at save time and at run time.

**Product Configuration.** Pick an opening; size, system and series default from it. Choose layout, finish, glass and optionally fixed panel sizes. The form previews live (debounced) and shows errors, warnings and totals. Save resolves components; **Approve** (Design or Estimation Engineer, Administrator) makes it the opening's active configuration and supersedes the earlier approved version. **New Version** copies any configuration as the next draft.

## 3. Data model

```mermaid
erDiagram
    NXG_LAYOUT_TEMPLATE ||--|{ NXG_LAYOUT_PANEL : cells
    NXG_PRODUCT_SYSTEM ||--o{ NXG_CALCULATION_RULE : governs
    NXG_PRODUCT_SERIES |o--o{ NXG_CALCULATION_RULE : "optional override"
    NXG_CALCULATION_RULE ||--o{ NXG_CALCULATION_RULE_CONSTANT : constants
    NXG_CALCULATION_RULE ||--|{ NXG_CALCULATION_RULE_LINE : lines
    NXG_PROJECT_OPENING ||--o{ NXG_PRODUCT_CONFIGURATION : "versions"
    NXG_PROJECT_OPENING |o--o| NXG_PRODUCT_CONFIGURATION : "approved"
    NXG_PRODUCT_CONFIGURATION }o--|| NXG_LAYOUT_TEMPLATE : uses
    NXG_PRODUCT_CONFIGURATION }o--|| NXG_PRODUCT_SERIES : of
    NXG_PRODUCT_CONFIGURATION ||--o{ NXG_CONFIGURATION_DIVISION : "panel sizes"
    NXG_PRODUCT_CONFIGURATION ||--o{ NXG_CONFIGURATION_COMPONENT : resolves
    NXG_CONFIGURATION_COMPONENT }o--o| NXG_PROFILE_MASTER : profile
    NXG_CONFIGURATION_COMPONENT }o--o| NXG_HARDWARE_MASTER : hardware
    NXG_CONFIGURATION_COMPONENT }o--o| ITEM : item
```

| DocType | Module | Type | Naming |
|---|---|---|---|
| NXG Layout Template (+ Layout Panel) | Product Engineering | master (+ child) | by name |
| NXG Calculation Rule (+ Constant, Line) | Product Engineering | master (+ 2 children) | `RULE-#####` |
| NXG Product Configuration (+ Division, Component) | **Aluworks Configurator** (new module) | document (+ 2 children) | `CFG-#####` |

`NXG Project Opening` gains a read-only **Approved Configuration** link. Status: Draft, Configured, Approved, Superseded.

## 4. Backend

| File | Role |
|---|---|
| `utils/formula.py` | safe evaluator and validator (pure) |
| `utils/layout.py` | grid validation, panel-size splitting, geometry (pure) |
| `utils/elevation.py` | SVG drawing from geometry (pure, escapes text) |
| `calculators/pipeline.py` | shared pipeline: geometry, rule selection, component generation, weight checks |
| `calculators/{aluminium,upvc,wood}/engine.py` | technology post-processing hooks |
| `calculators/resolve.py`, `rules.py`, `status.py` | catalogue lookup, rule validation, current-configuration pick (pure) |
| `calculators/service.py` | the only database-touching piece: loads masters, calls the pipeline |
| `aluworks_configurator/.../nxg_product_configuration.py` | validate, lock, version, approve |

## 5. API (whitelisted, `api/configurator.py`)

| Method | Purpose |
|---|---|
| `preview_configuration(doc)` | components, errors, warnings, summary and SVG for an unsaved form; saves nothing |
| `get_elevation_svg(configuration)` / `get_layout_svg(template)` | drawings |
| `approve_configuration(configuration)` | approve (Design/Estimation Engineer, Administrator) |
| `new_version(configuration)` | unsaved next-version copy |
| `create_configurations(enquiry, system, series, layout, finish, glass)` | draft one per active opening without a configuration; queued above 50 openings |

## 6. Validations

Layout: 1-8 columns, 1-6 rows, every cell exactly once, known panel types. Rule: valid constants (identifier, not reserved, unique); every formula parses and uses only known names; Profile needs role/code and length; Hardware needs type/code; Accessory needs an Item; series must belong to the system; one enabled rule per scope. Configuration: size above zero and **within series limits**; series belongs to system; layout technology matches; panel sizes fit; every formula evaluates; opening must be Active; approved/superseded are locked.

## 7. Workflow

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Configured: no unresolved components
    Configured --> Draft: edit leaves unresolved items
    Configured --> Approved: Approve
    Approved --> Superseded: newer version approved
    Approved --> [*]
```

## 8. Permissions

| Role | Layout Template, Rule | Product Configuration |
|---|---|---|
| Design Engineer | create, write | create, write, delete, approve |
| Estimation Engineer | read | create, write, approve |
| thinkNXG Administrator / System Manager | full | full |
| All other Aluworks roles | read | read |

No cost fields are added, so no permlevel-1 fields.

## 9. External integration flags

* **DXF/DWG and CAD** are not produced. The geometry JSON on each configuration is the neutral hand-off; DXF export is a separate integration.
* **Supplier catalogue import** (profile systems, hardware) and **real cutting formulas** are your data. `SAMPLE` rules (sliding window) are illustrative only.
* Free-form drawing, T-junction layouts, arched or shaped openings and curtain-wall unit grids are **not** covered by the panel grid.

## 10. Installation and first-run checklist

```bash
cd frappe-bench
bench get-app thinknxg_aluworks <path-or-git-url>      # or pull the new version
bench --site <site> migrate
bench --site <site> clear-cache && bench build --app thinknxg_aluworks
bench --site <site> execute thinknxg_aluworks.setup.sample_data.load_sample_masters   # optional demo + sample rules
bench --site <site> set-config allow_tests true
bench --site <site> run-tests --app thinknxg_aluworks   # 61 integration tests
```

1. Workspace shows cards *Configurator* and the new report; 13 layout templates exist.
2. Open *2 Panel Sliding*: the drawing shows two sliding panels.
3. With sample data: open a Project Opening > Create > Configure; choose the sample sliding system, series S1, layout *2 Panel Sliding*, glass *SAMPLE 6mm Clear*.
4. The preview draws the elevation and lists components; change the width and watch the glass sizes change.
5. Save (status *Configured*), **Approve**, then edit width: the form refuses; **New Version** works.
6. Set width above 3600: save is refused with the series limit.
7. Enquiry > Create > *Configure All Openings*; run *NXG Opening Configuration Status*.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Formulas cannot run arbitrary code | `test_rejects_unsafe_constructs` |
| 2 | Panel sizes split correctly and mismatches are refused | `test_layout.py` |
| 3 | A series rule overrides a system rule | `test_series_rule_overrides_system_rule` |
| 4 | Components, sizes and quantities match the formulas | `test_components_and_sizes` |
| 5 | Missing catalogue items are unresolved, not silent | `test_missing_catalogue_items_are_unresolved_not_errors` |
| 6 | Out-of-limit sizes are refused | `test_limits_and_inputs`, `test_out_of_limit_size_is_an_error` |
| 7 | uPVC adds reinforcement; wood rounds lengths | `TestEngines` |
| 8 | Approve supersedes, locks and links the opening | `test_approve_supersedes_and_updates_opening` |
| 9 | Unresolved blocks approval | `test_unresolved_blocks_approval` |
| 10 | Preview saves nothing | `test_preview_does_not_save` |
| 11 | Bulk configure skips existing and invalid openings | `test_bulk_create_skips_existing_and_out_of_limit` |
| 12 | SVG is well-formed and escapes text | `test_svg_is_well_formed` |

## 12. Tests

| Layer | Count |
|---|---|
| Framework-free unit tests (all phases) | 74 |
| Bench integration tests (all phases) | 61 |

## 13. What comes next

Phase 4 (Estimation, BOQ and costing) consumes approved configurations: quantity from the opening, wastage from settings, rates per company and currency on Cost Sheets.


## Configuration templates (1.5.0)

1. Configure an opening, then **Template > Save as New Template**. Give it a name and a description. **Update Template** replaces an existing one; to save under another name, use Save as New Template again.
2. On a new configuration choose **Template > Load Configuration Template**, pick a template from the list and press Load. The system, series, layout, finish, glass, size, panel sizes and components are filled in.
3. Adjust the size, finish, glass or anything else. The components, quantities and finish rates are recalculated from the new inputs; saving applies the normal validation.
4. On the template itself: **New Configuration** (for an opening), **Duplicate**, **Rename**, or disable/delete it.

The components saved in a template are a record of the structure at the time. They are always recalculated on load, so a loaded configuration follows today's masters, rules and cost sheet rates.


## Linear metre and perimeter in rules (1.5.1)

Besides W, H, CW, CH and the panel variables, a rule formula can use `LM` = (W + H) / 1000 and `PERIMETER` = 2 x (W + H) / 1000, in metres for one opening. Give the accessory item a cost sheet rate per metre.

| Component | Applies To | Kind | Quantity |
|---|---|---|---|
| Fasteners and gaskets | Frame | Accessory | `LM` |
| Silicone | Frame | Accessory | `PERIMETER / 4` |

For 5 openings of 1200 x 1000 mm: total linear metre = 2.2 x 5 = 11.00 m, perimeter of one opening = 4.40 m.
