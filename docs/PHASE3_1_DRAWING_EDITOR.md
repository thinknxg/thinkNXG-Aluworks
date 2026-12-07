# thinkNXG Aluworks - Phase 3.1 (Interactive Drawing Editor)

*Delivered as `thinknxg_aluworks` 0.3.1, a patch on Phase 3 (0.3.0). Phase 4 onwards is not started.*

## 0. Status, decisions and assumptions

**Verified.** `tools/validate_app.py`: 2,122 checks against `frappe` and `erpnext` `version-16`, 0 failures, including JavaScript syntax and a check that every `/assets/...` and `frappe.call` target resolves. 101 framework-free unit tests pass: 22 are new for this patch. The validator also now runs the 5 formula tests from Phase 3, which its test-file pattern had been skipping (found and fixed in this patch). The ghost-line arithmetic in the browser is checked against the Python rules with 12 shared cases (`node tests/js/test_editor_model.js`). The editor's events (drop, click, drag, keyboard, undo, refusal) were also exercised in a simulated browser (jsdom); that harness is not shipped. The new endpoints were run against a stubbed `frappe`.

**Not yet run.** Nothing here has run in a real browser or on a bench: the 7 new integration tests (68 in total), pointer capture and touch dragging, dragging a palette chip onto the drawing, focus rings, and how the editor sits inside the desk form. Run section 10 first and treat any failure as a Phase 3.1 defect.

**Your decision.** Add drag-and-drop on the drawing as a Phase 3.1 patch before Phase 4.

**Assumptions I made (tell me if any is wrong).**

| # | Assumption | Impact if wrong |
|---|---|---|
| E1 | Dividers snap to **5 mm** and no panel may be narrower than **100 mm**. Both are constants in `utils/editor.py`, not settings. The series limits still apply to the overall size only. | Low |
| E2 | A drag stores every panel size except the last along that axis; the last takes what is left. Changing the overall width later therefore changes only the last panel. *Equal widths* / *Equal heights* clear the sizes. | Medium |
| E3 | Panel type changes are stored **on the configuration** (`panel_overrides`), not on the layout template. Only cells that differ are stored. The template stays the default for every other cell. | Medium |
| E4 | The grid (number of columns and rows) can be changed **only on a Layout Template**. A configuration cannot add or remove a column. There is no *Save as new template* from a configuration yet. | Medium - tell me if you need it |
| E5 | Layout templates have no default panel sizes, so dividers cannot be dragged there. The template drawing is nominal 1200 x 1200 mm and edits panel types and the grid only. | Low |
| E6 | Changing the layout template on a configuration **clears** its panel sizes and panel type changes (with a notice), because they belong to the old grid. | Low |
| E7 | Editing is possible on *Draft* and *Configured* configurations. *Approved* and *Superseded* stay locked; use **New Version**. | Low |
| E8 | The undo history lives in the open form only. It is not saved, and reloading the form clears it. | Low |

## 1. Business requirements

| Need | How Phase 3.1 meets it |
|---|---|
| Resize panels by dragging, as on the drawing board | Drag a mullion or transom; sizes snap to 5 mm and show live |
| Change a panel from fixed to casement without opening a table | Drop a panel type from the palette onto the cell, or select the cell and pick a type |
| Design a new layout visually | On a Layout Template, add or remove columns and rows and set each cell |
| Never lose work by accident | Undo and redo; the server refuses impossible sizes and explains why |
| Same rules for every user and device | The server decides every edit; the browser only reports what the user did |

## 2. Functional specification

**Product Configuration drawing** (Draft or Configured, user can write):

* **Drag a divider.** Vertical mullions resize columns; horizontal transoms resize rows. The two neighbouring panels trade size and the overall opening never changes. A dashed ghost line and the size labels along the top and right edges update while dragging. On release the server snaps, clamps and redraws.
* **Keyboard.** Focus a divider and press the arrow keys (5 mm; Shift = 50 mm).
* **Change a panel type.** Drag a chip from the palette onto a cell, or click a chip to arm it and click cells (Esc disarms), or select a cell and use the type list. *Back to layout type* removes the change.
* **Equal widths / Equal heights / Reset all**, **Undo** and **Redo** (also Ctrl or Cmd + Z, with Shift to redo).
* Edits fill the form's *Panel Sizes* and *Panel Type Changes* tables and mark the form unsaved. Nothing is stored until **Save**; save runs the full calculation again.

**Layout Template drawing** (user can write):

* Click a cell to select it; set its panel type; **Column right of this**, **Row below this**, **Remove this column / row**, **Add column**, **Add row** (maximum 8 x 6).
* **Fill missing cells** completes an incomplete grid with *Fixed* panels so the drawing can be shown. A new template starts as one *Fixed* panel.
* The drawing now updates as you type in *Columns*, *Rows*, the face widths and the panel table.

**Approved configurations** show the static drawing only.

## 3. Data model

| DocType | Change |
|---|---|
| `NXG Configuration Panel` | **New** child table: `row_no`, `col_no`, `panel_type` |
| `NXG Product Configuration` | New table field `panel_overrides` in a collapsible section *Panel Type Changes* |

How the drawing is assembled:

```mermaid
flowchart LR
  T["NXG Layout Template<br/>grid and default panel types"] --> C["NXG Product Configuration"]
  D["divisions<br/>panel sizes"] --> C
  O["panel_overrides<br/>cells that differ"] --> C
  C --> G["geometry"]
  G --> K["components"]
```

## 4. Backend

* `utils/editor.py` (framework-free): `move_divider`, `snap`, `division_rows`, `apply_config_edit`, `apply_template_edit`, `limits`.
* `utils/layout.py`: `apply_panel_overrides` merges the changes into a copy of the template; the template is never modified.
* `calculators/pipeline.py`: applies the overrides before the geometry is built, so components, glass sizes and hardware follow the changed panel types. Overrides outside the grid or with an unknown type are errors.
* `public/js/nxg_drawing_editor.js`: one script for both forms. It lays transparent hit areas over the server's SVG, using the geometry in millimetres.

## 5. API (whitelisted, `api/configurator.py`)

| Method | Purpose |
|---|---|
| `editor_config_edit(doc, op)` | Apply one edit to an unsaved configuration form; returns new `divisions`, `panel_overrides` and a fresh preview. Saves nothing. Refused for Approved and Superseded. |
| `editor_template_edit(doc, op)` | Apply one edit to an unsaved Layout Template form; returns `columns`, `rows`, `panels` and a preview. |
| `preview_layout(doc)` | Nominal drawing of an unsaved Layout Template form. |
| `preview_configuration(doc)` | Unchanged, plus `editor` limits and the geometry used by the editor. |

Operations: `move_divider`, `reset_axis`, `set_panel_type`, `reset_panel`, `reset_all` (configuration); `set_panel_type`, `add_column`, `remove_column`, `add_row`, `remove_row`, `complete` (template).

How one drag travels:

```mermaid
sequenceDiagram
  participant U as User
  participant E as Editor in the browser
  participant S as api/configurator.py
  participant R as utils/editor.py
  U->>E: drag divider 1 by 52 mm
  E->>E: ghost line and live sizes (same snap and minimum)
  U->>E: release
  E->>S: editor_config_edit(form, move_divider, Column, 1, 52)
  S->>R: apply_config_edit(state, layout, op)
  R-->>S: divisions and panel_overrides, or errors
  S->>S: run the configuration for the preview
  S-->>E: new sizes, SVG and geometry
  E->>E: write the rows into the form, redraw, push undo
```

## 6. Validations

* Divider must exist; two neighbours need at least 2 x 100 mm; a drag past the limit stops at 100 mm.
* Panel type must be one of the eleven types; the cell must be inside the grid.
* Grid limits 8 columns x 6 rows; at least one column and one row.
* Overrides: unknown type, cell outside the grid, or the same cell twice are errors on save and in the preview.
* A refused edit changes nothing and the drawing shows *Not applied* with the reason.

## 7. Workflow

No new statuses. Approving a configuration locks its sizes and panel type changes with everything else; **New Version** copies them into the next draft.

## 8. Permissions

The edit endpoints only calculate and need read access to the document type; **saving** needs the existing write permission (Design Engineer, Estimation Engineer, Administrator and System Manager on configurations; engineering roles on layout templates). Users without write permission see the drawing without any editing controls.

## 9. External integration flags

* No CAD or CNC dependency. The drawing is SVG; DXF export is still a separate integration.
* **Touch.** Dragging a divider uses pointer events and should work on tablets. Dragging a palette chip is a browser drag-and-drop and generally does not work on touch screens; click a chip to arm it, then click cells.
* The panel grid still does not cover T-junctions, arches or curtain-wall unit grids.

## 10. Installation and first-run checklist

```bash
cd frappe-bench
bench get-app thinknxg_aluworks <path-or-git-url>      # or pull the new version
bench --site <site> migrate
bench --site <site> clear-cache && bench build --app thinknxg_aluworks
bench --site <site> set-config allow_tests true
bench --site <site> run-tests --app thinknxg_aluworks   # 68 integration tests
node apps/thinknxg_aluworks/thinknxg_aluworks/tests/js/test_editor_model.js
```

Hard-refresh the browser once so the new script is loaded.

1. Open Layout Template *2 Panel Sliding*: the drawing appears with a palette above it.
2. Select a cell, change its type, click **Add column**; the grid grows and the drawing updates. Save is not required to see it.
3. Open a Product Configuration in Draft or Configured: sizes show along the top and right edge.
4. Drag a vertical mullion: the ghost line follows, the sizes snap to 5 mm, and *Panel Sizes* gains rows. Overall width is unchanged.
5. Drag a chip (for example *Louver*) onto a panel; *Panel Type Changes* gains a row and the components list changes.
6. Try dragging past the neighbour: it stops at 100 mm. **Undo** and **Redo** step through your edits.
7. Focus a divider with Tab and use the arrow keys.
8. Save, **Approve**: the editing controls disappear and the form refuses changes. **New Version** is editable again.
9. Change the layout template on a draft: you are told the sizes were cleared.

## 11. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | A drag keeps the overall size and the neighbours' total | `test_drag_keeps_overall_size_and_neighbour_total` |
| 2 | Snap and the 100 mm minimum hold | `TestMoveDivider`, `test_clamped_to_minimum_panel` |
| 3 | The browser ghost line agrees with the server | `tests/js/test_editor_model.js` (shared cases) |
| 4 | A second drag does not duplicate or lose earlier sizes | `test_second_drag_replaces_not_duplicates` |
| 5 | Panel type changes reach geometry and components | `test_pipeline_uses_the_overrides`, `test_panel_type_change_is_saved_and_copied_to_a_new_version` |
| 6 | The template is never modified by a configuration | `test_override_is_applied_to_the_drawing_not_the_template` |
| 7 | Bad edits are errors, not exceptions | `test_bad_requests_are_errors_not_exceptions` |
| 8 | Grid edits keep a complete, valid grid and respect 8 x 6 | `TestTemplateEdit` |
| 9 | Editing saves nothing until the form is saved | `test_drawing_edit_returns_sizes_and_preview_without_saving`, `test_drawing_edit_adds_a_column_without_saving` |
| 10 | Locked configurations cannot be edited | `test_drawing_edit_is_refused_on_a_locked_configuration` |
| 11 | Dragged sizes survive save | `test_dragged_sizes_are_saved_with_the_configuration` |

## 12. Tests

| Layer | Count |
|---|---|
| Framework-free unit tests (all phases) | 101 |
| Browser-model parity cases (node) | 12 move cases and 4 snap cases |
| Bench integration tests (all phases) | 68 |

## 13. What comes next

Open from before: your Sidebar/Dock export and the first-run results for Phases 1 to 3. Phase 4 (Estimation, BOQ and costing) starts only after you approve this patch. A *Save layout as new template* action on the configuration drawing is a small follow-on if you want it.
