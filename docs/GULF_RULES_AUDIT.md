# Gulf Extrusions calculation rules: audit (version 1.46.0)

Scope: the generated rules for the ten Gulf systems, checked against the profile library (470 profiles), the 68 accessory
Items, the 17 hardware pieces, the 32 glass specifications and the 19 layout templates. Method: every rule line was
listed and checked by script against the library, then the corrected rules were calculated on a demo site.

## Fixed in 1.46.0

| # | Finding | Effect | Fix |
|---|---|---|---|
| 1 | Hinged 45, TB 600 and both door systems cut the horizontal transom as one full-width bar (`CW`, `ROWS - 1`), while the vertical mullion is also full height | In any layout with a mullion and a transom (for example fixed top over two casements) the two bars cross and the transom is cut through the mullion | Transoms are cut between the mullions, `(CW - (COLS - 1) * MULLION) / COLS`, quantity `(ROWS - 1) * COLS`, as Vortex 70 and Curtain Wall 50 already did. With one column the result is unchanged |
| 2 | TB 105 sash had three pieces of 20519 (two horizontals and one vertical) but four corner cleats, and the thermal strip quantity assumed four | The BOM was one 20519 vertical short on every sash | Two verticals (`PH`, quantity 2). The catalogue 3D page "Sash with interlock" shows four 20519 pieces, four CA-20519 cleats and the 25592 interlock added on one side |
| 3 | Gasket on the sash used the opening size, not the sash size: Hinged 45 GE-G-013, TB 600 600.13.008 | Slightly long (28 mm per side) | Use the sash outside, `PW - sash_gap`, `PH - sash_gap` |
| 4 | Hinged 45 door leaf GE-G-013 and GE-G-012 used the full opening height with the leaf width | Slightly long | Use the leaf size, `PH - leaf_gap` and `PW - leaf_gap` |
| 5 | Nothing compared the glass thickness with the system | A 36 mm unit could be quoted on a system that takes 28 mm | New Min and Max Glass Thickness on the series (set from the catalogue by `gulf_glass.load`); the calculator warns when the glass is outside them |

Sites that already have these rules: run `gulf_rules.correct_rules`. It changes a line only when it still has exactly the
values the earlier version generated.

## Checked and correct

* Every profile code in every rule exists in the library with a weight above zero (kg/m).
* Frame lengths: perimeter closes with 45 degree mitres (frame horizontal and vertical pieces, two each, or top and sides
  for doors with a threshold).
* Sash lengths follow the openings (`PW`, `PH`, with `overlap` on sliding sashes, `sash_gap` on casements); each sash
  has four pieces and, where the catalogue shows them, four corner cleats.
* Gasket lengths follow the glass or sash perimeter they run on; screws, end caps and cleats match the catalogue pages.
* Glass: width and height come from the sash or panel less the stated deduction; area is width times height times
  quantity; weight is area times the specification's kg per m2 (2.5 kg per m2 per mm of glass).
* Double glazed units: composition drives thickness, pane count and the toughened and laminated flags.
* Hardware lines that carry a rating are compared with the glass weight of the same panel (accessory lines by Item).
* Thermal-break profiles are carried as the assembled profile (for example 20518 = 19481 + 19482); weights are the
  assembled weight.

## Open items: need Gulf Extrusions data, not changed

1. **Hardware capacity.** All 17 Rated Sash Weights are 0 (no source), so the capacity check cannot warn yet.
2. **Hinge and roller quantities** are typical figures (2 hinges up to 1500 mm high, otherwise 3; 3 per door; 2 rollers
   per sash). They are not tied to the sash weight until ratings exist.
3. **TB 105 interlock count.** A two-panel slider gets three 25592 interlock pieces: one on each sash and one from the
   Vertical Mullion rule. The catalogue shows the interlock on a "sash with interlock" (one per meeting stile). Needs the
   fabricator's confirmation of how many to cut; not changed.
4. **Bead selection by glass thickness.** The catalogues give one bead per system (10464 and 10372), with no thinner or
   thicker alternative, so there is nothing to select between.
5. **Wool pile and weather seal.** The catalogue brushes (3, 8, 10 mm and the 4 mm door brush) are placed as listed, with
   the positions assumed in 1.40.0 and 1.41.0.
6. **Glass thickness limits.** Hinged 45 (4 to 28 mm), TB 600 (18 to 38 mm) and Vortex 70 and Curtain Wall 50 (6 to 32 mm)
   are stated in the catalogues. TB 105 and Montana 120 are set to a 24 mm unit from the catalogue rubbers, which say
   "to hold 24 mm", and may accept a range. Sliding 105/125 states none.
7. **Assumed constants** from earlier versions still to confirm: glass deductions, `overlap`, `sash_gap`, `leaf_gap`.
8. **Lock and handle compatibility.** Montana (GUXPCM0100 with GUXBSM0100), Hinged 45 (HA-45) and TB 600 (600.16.020 and
   .021) pieces are each matched to their own system; the Hinged 45 door has no lock piece in the catalogue.
