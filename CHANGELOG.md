# Changelog

## 1.47.0

Download and Upload buttons on the Openings table of NXG Site Survey. Download sends the rows shown in the form, saved or not, as `NXG_Site_Survey_Openings.xlsx` or `.csv`, with the field labels as headers and numbers kept as numbers (CSV is UTF-8 with a byte order mark; text that starts with `=`, `+`, `-` or `@` is protected from formula execution and restored on upload). Upload (draft surveys only) reads an .xlsx (first sheet) or .csv, checks it against the table's own fields and shows a preview with the number of new, updated, unchanged and invalid rows before anything is added; invalid rows are listed with the sheet row and column and are not imported. An opening that already has the same building, floor, room and opening number in the table is left unchanged, or updated from the filled cells of the file if you choose that; a repeat inside the file is rejected. Imported rows go into the form and are saved with the usual Save, so the survey's own validation, opening numbering and totals run as always. Columns come from the table definition at run time (read-only, hidden and attachment fields are not included); required columns are Floor, Category, Width and Height, and an unknown or repeated column rejects the file. No calculation rule, profile, glass or hardware logic is changed and no new dependency is added (openpyxl ships with thinkNXG). Files: `utils/survey_sheet.py`, `api/survey_sheet.py`, the Site Survey client script and `tests/test_survey_sheet.py`. Run `migrate` and clear the cache.

## 1.46.0

Audit of the Gulf Extrusions calculation rules against the profile, hardware, accessory, glass and layout data (findings in docs/GULF_RULES_AUDIT.md). Fixed: (1) Hinged 45, TB 600 and both door systems cut the horizontal transom as one full-width bar that crossed the vertical mullion; transoms are now cut between the mullions, one piece per column, as on the curtain walls (no change with one column). (2) The TB 105 sash had one 20519 vertical instead of two, so each sash was one profile short of its four corner cleats; it now has two. (3) Sash gaskets use the sash outside (Hinged 45 GE-G-013 and TB 600 600.13.008) and the Hinged 45 door leaf gaskets GE-G-013 and GE-G-012 use the leaf size. (4) Glass thickness is now checked: NXG Product Series has Min Glass Thickness beside Max Glass Thickness, `gulf_glass.load` fills both from the catalogues, and the calculator warns when the chosen glass is thinner or thicker than the series takes (no limits set means no warning). New `gulf_rules.correct_rules` applies fixes 1 to 3 to rules you already have, changing a line only when it still has exactly the values the earlier version generated. Open items that need Gulf Extrusions data (hardware ratings, hinge counts, the TB 105 interlock count) are listed in the audit. Run `migrate`, then `gulf_rules.correct_rules`, then `gulf_glass.load`.

## 1.45.0

Layout templates for the Gulf Extrusions systems. `gulf_layouts.load` creates 19 NXG Layout Templates, all named "Gulf ...", for aluminium: windows (4 panel sliding, 3 panel sliding with a fixed left or right panel, 2 panel fixed, fixed top with 2 casements, a casement with a fixed side light on either side), doors (single door left or right with a fanlight or a side light, double door with a fanlight) and curtain walls (2x2, 3x2, 3x3 and 4x3 fixed grids, a 3x3 grid with a centre top hung vent, a 3x2 grid with top hung vents on the top row, a 2x3 grid with a casement pair). Each template's description lists the Gulf systems whose calculation rules cover all of its panel types, mullions and transoms, and a unit test checks that for every system listed. Frame and mullion faces (50 mm frame, 60 mm mullion on windows and doors, 50 mm on curtain walls) are typical values, not Gulf Extrusions data: change them on a template if the profile faces differ. The generic templates that ship with the app are unchanged. Run `bench --site <site> execute thinknxg_aluworks.setup.gulf_layouts.load`.

## 1.44.0

Hardware Masters for the Gulf Extrusions operating hardware. `gulf_hardware.load` creates a Hardware Master for each of the 17 hardware pieces (rollers, handles, locks, hinges, stay arms, the TB 600 hardware set, the roller holding strip and the roller screw), each linked to the Item the rules already use, so rule quantities do not change. The Rated Sash Weight is 0 (not known) because neither the Gulf Extrusions catalogues nor any public source gives a load rating for these parts; nothing was estimated. Enter the rating on each Hardware Master, or in `gulf_hardware_data.RATINGS`, from Gulf Extrusions' technical data. The calculator now also checks an accessory line against the rating of the Hardware Master that has the same Item, warning when a panel's glass is heavier than the rating; a rating of 0 never warns. Existing rules need no change. Run `gulf_extrusions.load` and then `bench --site <site> execute thinknxg_aluworks.setup.gulf_hardware.load`.

## 1.43.0

The Gulf Extrusions glass specifications now have a stock Item and a sheet size. `gulf_glass.load` creates one Item per specification (code `GE-GL-` plus the composition, for example `GE-GL-IGU-4T-20A-8T`, item group Glass, unit Square Meter, stock and purchase item) and links it, and sets the sheet size to 6000 x 3210 mm, the usual jumbo float sheet; the Gulf catalogues give no glass sheet size, so confirm it with your glass supplier. Specifications loaded by 1.42.0 get the Item and sheet size when they lack them; an Item link or sheet size you have set is never changed. The purchase rate is still zero.

## 1.42.0

Glass specifications for the Gulf Extrusions systems: `gulf_glass.load` creates 32 NXG Glass Specifications, all named "GE ...": plain float glass in 4, 5, 6, 8, 10 and 12 mm, the same thicknesses toughened, laminated 6.38, 8.38, 10.38 and 12.38 mm, 12 air-filled and 4 argon-filled double glazed units. Thickness, pane count and the toughened and laminated flags come from the composition. The catalogue glass ranges are the limits: Hinged 45 and its door 4 to 28 mm, TB 600 and its door 18 to 38 mm, Vortex 70 and Curtain Wall 50 6 to 32 mm (including the 4 + 20 + 8 = 32 mm unit the Curtain Wall 50 catalogue gives as its example); TB 105 and Montana 120 hold a 24 mm double glazed unit; the Sliding 105/125 catalogue states no range. The load also sets Max Glass Thickness on those series when it is empty. The catalogues give no glass prices, so every purchase rate is zero, and no sheet size or Item is set. A specification that already exists is never changed. Run `bench --site <site> execute thinknxg_aluworks.setup.gulf_glass.load`.

## 1.41.0

The four items left out of 1.40.0, added with stated assumptions because the catalogues do not fix their placement. (1) Door brushes: BRUSH-4MM (4 mm brush for swing doors) along the bottom of the Hinged 45 Door and TB 600 Door leaves, `(PW - leaf_gap) / 1000`. (2) Fly screen brushes: the Sliding 105/125 catalogue lists a 10 mm fin brush for the fly screen profile; it is added to the Sliding 105/125 Frame as BRUSH-10MM, `2 * H / 1000`, only when the new rule constant `fly_screen` is 1 (it is 0 by default, because fly screens are not part of the rules). (3) TB 105 thermal strips: THERMAL-STRIP-TB105, two per profile length on the frame and on the Sliding Left and Right sashes; the catalogue does not state the strip width or reference. (4) Vortex 70 and Vortex 70 Kit B thermal strips CW/70 RUB/4, GE-I-01 and GE-I-02, two per profile length: GE-I-01 follows the mullion profile (edge mullions and mullions), GE-I-02 the transom profile (edge transoms and transoms) and CW/70 RUB/4 the vent sash; the catalogue lists the strips without saying which profile each belongs to, so this split is an assumption to check (the catalogue prints GE-I-02 as GE-1-02). `gulf_rules.add_missing_lines` now also adds a constant a rule lacks (fly_screen), never changing one you edited. Run `gulf_extrusions.load`, then `gulf_rules.add_missing_lines`.

## 1.40.0

The last open items of the Gulf Extrusions accessory pass. (1) Montana interlock: Sliding Right now has the 22153 interlock profile (it is an Interlock; it was Other) with its EPDM-20503-1 rubber, 8 mm brush, top and bottom end caps (BEC-22153) and interlock screws. (2) Dust proof profiles: 10657 on the Sliding 105/125 frame and 22414 on the Montana frame, each with an 8 mm brush along it. (3) TB 105 interlock 25592 end caps, top and bottom; the catalogue shows them but gives no reference, so the Item is named ENDCAP-25592 and has no Gulf part number. (4) Thermal strips: 16 mm polyamide strips, two per profile length, on the Montana frame and sashes and the TB 600 frame and casement sashes (the catalogues give no reference, so the Item THERMAL-STRIP-16MM has no Gulf part number; the TB 105 strip width and the Vortex GE-I-01 / GE-I-02 placement are not shown, so those are not added). (5) Installation screws SCR-60, one every 600 mm along the top frame (Sliding 105/125, Montana) and along the door bottom frame, plus SCR-32 for the Hinged 45 door threshold. (6) Hinged 45 door leaves also get the outer contact, central and inner gaskets (GE-G-013, GE-G-018, GE-G-012) round the sides and top, as on the door side section. `gulf_rules.add_missing_lines` replaces `add_accessory_lines` (which still works): it appends accessory lines and profile lines a rule lacks, and still never changes a line you edited. Door brushes (BRUSH-4MM) are not added: no drawing shows where they go. Fly screen brushes are not added: fly screens are not part of the rules. Run `gulf_extrusions.load`, then `gulf_rules.add_missing_lines`.

## 1.39.0

More accessory lines for the Gulf Extrusions rules (21 more catalogue accessories, 56 in all). Gaskets: Hinged 45 windows (front glazing GE-G-002 and bead GE-G-011 by glass perimeter, outer contact GE-G-013 and central GE-G-018 round the sash, from 3D page 124) and the Hinged 45 fixed light; the Sliding 105/125 fixed light (GE-G-002 and GE-G-011, detail B1/B2); the TB 105 frame (EPDM-20517 round the frame); the Montana frame (EPDM-20501-1 filler); Vortex 70 and Curtain Wall 50 mullions, transoms and edge members (Vortex CW/70 RUB/3 on both edges and RUB/2 central; Curtain Wall 50 GE-G-055 on the structure and GE-G-033 on the pressure plate). Door gaskets: both Hinged 45 door sides of the bottom gasket (GE-G-025, detail R1) and glazing gaskets on door leaves and fixed lights. Brushes: 3 mm sash brush (Sliding 105/125 and TB 105) and 10 mm fin brush (Montana), two vertical edges per sash. Screws: sash corner screws (SCR-45 for Sliding 105/125 and TB 105, SCR-32 for Montana, 8 per sash) and interlock screws SCR-19. End caps for interlock 13012 (Sliding 105/125). Deflectors and drainage valves: two of each on Sliding 105/125 and Montana frames and on each Hinged 45 casement. The gasket positions come from the catalogue 3D and assembly pages; every quantity (8 screws per sash, 2 drainage valves, 2 brushes, central gasket lengths) is a typical figure to check against Gulf Extrusions' bill of materials. If you already ran `add_accessory_lines` from 1.38.0, the Hinged 45 Door bottom gasket (GE-G-025) was one strip; the catalogue shows two, so change its quantity to `2 * (PW - leaf_gap) / 1000`. Run `gulf_extrusions.load` and then `gulf_rules.add_accessory_lines` to get the new lines on rules you already have. Not covered: TB 105 end caps (the catalogue gives no reference), the Montana 22153 interlock profile and its end caps (the Montana rule has no interlock profile line), brushes on doors, the dust-proof and fly screen brushes, thermal strips, and installation screws (SCR-60).

## 1.38.0

Gasket, cleat and hardware lines for the Gulf Extrusions rules. 35 catalogue accessories become Items (`GE-ACC-<reference>`, item group Aluminium Accessories; gaskets in metres, the rest in pieces) and the rules use them as Accessory lines. Added: glazing gaskets by glass perimeter, corner cleats (Montana 20501/20503, TB 105 20517/20519), sliding rollers, handles and locks (Montana, TB 105, Sliding 105/125), Hinged 45 hinges and handle, TB 600 side hung hardware set with its frame and sash gaskets, door hinges, handles and bottom rubbers for both door systems, and the stay arm and locking system on the Vortex 70 (both kits) and Curtain Wall 50 vents. New rules include the lines; for rules you already loaded run `bench --site <site> execute thinknxg_aluworks.setup.gulf_rules.add_accessory_lines`, which only appends lines that are missing and never changes a line you edited. Quantities (4 cleats per frame or sash, 2 rollers per sash, 2 or 3 hinges by height, 2 stay arms per vent) and which gasket goes where follow the catalogue drawings I read and are typical, so check them against Gulf Extrusions' bill of materials. These accessories are Items, not NXG Hardware Master records, because the catalogues give no sash weight ratings. Not covered: Hinged 45 window gaskets, Sliding 105/125 and TB 105 frame gaskets and fixed-light gaskets, Vortex 70 and Curtain Wall 50 mullion and transom gaskets, screws other than the roller screws, end caps, deflectors, drainage valves and brushes.

## 1.37.0

Two more Gulf Extrusions curtain wall pieces. (1) The second Vortex 70 kit (mullion 13509, transom 13510, sash 13511, catalogue 3D pages 86-87) is its own system, Gulf Vortex 70 Kit B Curtain Wall (series GE-VX70B), with the same seven rules as Vortex 70 on the new codes; a system uses one set of rules, so the kits are separate systems. The three profiles now belong to Kit B; sites that loaded 1.33.x keep their old masters for them in the Vortex 70 series, unused, and can disable them. (2) Curtain Wall 50 vents: Casement Left, Casement Right and Top Hung, using vent frame 10744 and sash 13212 (3D page 102). `sash_gap` (40) and `glass_deduction` (130) are typical values to confirm with Gulf Extrusions. Profiles 13212, 13213, 13913, 13640 and 15907 are Sash (they were Frame): the catalogue calls them Curtain Wall Sash Profiles. Stay arms and hinges are not covered. Run `gulf_extrusions.load` and then `gulf_rules.load`.

## 1.36.0

Montana TB 120 Sliding gets Fixed and Vertical Mullion rules, from assembly details B2 to B5 (fixed top and side lights). Fixed: each light is held between a 22154 glass stop on the inside and outside faces (4 pieces per edge pair, 45 degree cuts), with glass at the panel size less `glass_deduction` (40). Vertical Mullion: profile 20505, full opening height, columns minus one. 20505 is now a Mullion (it was Interlock) and 22154 a Bead (it was Other); `apply_roles` moves them. The horizontal transom 20502 between a fixed top light and the sashes, the 20504 side adaptor and the gaskets are not covered. `glass_deduction` is a typical value to confirm with Gulf Extrusions. Run `gulf_extrusions.load` and then `gulf_rules.load` again.

## 1.35.0

Calculation rules for the Gulf Extrusions curtain wall systems. Vortex 70 (4-way structural glazing): Frame, Vertical Mullion, Horizontal Transom, Fixed, Casement Left, Casement Right and Top Hung, using mullion 14015, transom 14128 and vent sash 81201. Curtain Wall 50 (pressure plate): Frame, Vertical Mullion, Horizontal Transom and Fixed, using the 13794 mullion/transom with pressure plate 11388, adaptor 11472 and cover cap 11069. Mullions run the full height; transoms are cut between the mullions (qty rows minus one times columns). Constants `glass_bite`, `glass_clearance` (and `sash_gap`, `glass_deduction` on the Vortex vents) are typical values to confirm with Gulf Extrusions. Vortex 70's second kit (mullion 13509, transom 13510, sash 13511) and Curtain Wall 50 vents are not covered. Profiles 14128 and 13510 are Transom (they were Mullion); `apply_roles` now handles any listed role correction.

## 1.34.1

Two door systems for Gulf Extrusions: Gulf Hinged 45 Door and Gulf TB 600 Door (category Door, hinged, one series each), with their own profile masters and calculation rules: Frame, Vertical Mullion, Horizontal Transom, Door Leaf Left, Door Leaf Right and Fixed. The profiles come from the catalogue door 3D pages (Hinged 45: frame 12985, adaptor 10692, leaf 13126, bottom profile 13006, threshold 10077, bead 10464; TB 600: frame 20211, leaf 20213, bottom profile 20227, threshold 09006, bead 10372). A die used by a window and a door has one Profile Master per series. Constants `leaf_gap`, `glass_deduction_w`, `glass_deduction_h` and `bead_allowance` are typical values to confirm with Gulf Extrusions. Profile 10077 is a threshold, not a rail. Run `gulf_extrusions.load` and then `gulf_rules.load`.

## 1.34.0

Calculation rules for Gulf Extrusions Hinged 45 and TB 600 casement windows: Frame, Vertical Mullion, Horizontal Transom, Casement Left, Casement Right and Fixed. Profiles come from the catalogue 3D section and assembly pages (Hinged 45: frame 12984, sash 12986, T profile 14689, bead 10464; TB 600: frame 20206, sash 20207, mullion 20208, bead 10372). Constants `sash_gap`, `glass_deduction` and `bead_allowance` are typical values to confirm with Gulf Extrusions. Door rules are not included: the doors use different profiles (Hinged 45: frame 12985 and sash 13126; TB 600: frame 20211 and leaf 20213) and need their own system and series. TB 600 profile 10372 is now a Bead (it was Other). Run `gulf_rules.load` again to add the new rules.

## 1.33.3

Calculation rules for the Gulf Extrusions sliding systems (Sliding 105-125, TB 105 Sliding, Montana TB 120 Sliding): Frame, Sliding Left, Sliding Right, and for the first two also Vertical Mullion and Fixed. Run `bench --site <site> execute thinknxg_aluworks.setup.gulf_rules.load` after the profile library. Each rule is tied to the system's series, uses the profile codes shown on the catalogue 3D section pages, and carries the editable constants `overlap` and `glass_deduction` (typical values, to be confirmed with Gulf Extrusions fabrication data). An active rule that already exists is never overwritten. Hardware and accessories are not in the rules because no hardware masters exist for Gulf Extrusions yet.

Also corrects 25 Sliding 105-125 profiles that 1.33.0 had put under Frame: 24 are sash profiles and 13012 is the interlock profile. `apply_roles` (also run by `load`) moves them, and only profiles that are still Frame.

## 1.33.2

Profile roles for the Gulf Extrusions library, read from the catalogue page headings and the labels on the drawings. About 300 profiles (plus 20517 and 20518, two TB 105 frames the first extraction had missed) that carried the placeholder role "Other" now have Frame, Sash, Mullion, Transom, Interlock, Rail, Stile, Adapter, Bead or Reinforcement. Mullion/Transom pages are given Mullion, and Sash/Interlock pages Sash, and both stay marked [check role] because the catalogue uses one page for two roles. 19 profiles on unlabelled drawing pages (mostly Hinged 45 door sections) stay Other until someone checks them. Existing sites run `gulf_extrusions.apply_roles` (also run by `load`); it changes only profiles whose role is still Other.

## 1.33.1

Gulf Extrusions library is now complete and linked. The same load command also creates the supplier (Gulf Extrusions Co. LLC), the item group Aluminium Profiles, seven Product Systems with one Product Series each (Sliding 105-125, TB 105 Sliding, Montana TB 120 Sliding, Hinged 45, TB 600 Hinged, Vortex 70 Curtain Wall, Curtain Wall 50), one stock Item per profile (GE-<die number>, unit Meter, weight per metre, supplier part number) and links every Profile Master to its series and item. A profile used by several systems has one Profile Master per series, all pointing at the same Item. Profiles loaded by 1.33.0 are linked in place. Nothing that already exists is overwritten.

## 1.33.0

Gulf Extrusions profile library: 468 aluminium profiles from the Gulf Extrusions catalogues (Sliding 105/125, TB 105 Sliding, Montana TB 120 Sliding, Hinged 45, Vortex 70, Curtain Wall 50 and TB 600) with die number, weight per metre, the systems each belongs to and, for thermal break profiles, the two aluminium parts it is made from. Load with `bench --site <site> execute thinknxg_aluworks.setup.gulf_extrusions.load`; it is safe to run again and never overwrites a profile you have edited (`overwrite=1` restores catalogue values). Profile role is set only where the catalogue's section heading makes it clear (Frame, Sash, Bead); the other profiles load as Other and are marked "[check role]" in the description. Standard bar length is set to 6000 mm (the catalogues do not state it). Rates are not included.

## 1.32.2

Extra Components: a row added with Add Row is editable by itself (Kind, Description, Profile, Hardware, Item, Length, Width, Height, Cut, Qty): the lock now applies only to calculated rows (those with an Element), so it no longer depends on a form script running. A hand-added row is recognised as an extra on save even if it carries no flag. Run `bench migrate`, `bench clear-cache` and hard-refresh the browser.

## 1.32.1

Extra Components: Add Row now redraws the new row so Kind, Profile, Hardware, Item, Width, Length, Qty and Description are editable straight away; Width, Profile, Hardware and Item are shown in the Components grid. Run `bench migrate` and hard-refresh the browser (Ctrl+Shift+R).

## 1.32.0

Extra Components: a one-off component can be added by hand in a Product Configuration and in a Configuration Template (Add Row in the Components table). Choose the kind and fill what it needs: Profile (profile and length), Glass (width and height), Hardware (hardware item) or Accessory (item), with the quantity. Extra rows are marked Extra, are never removed when the calculated rows are rebuilt (save, resize, new version), count in the summary totals, and flow into the estimate costing, BOM and cutting list. A template saved from a configuration carries its extras, and a configuration made from a template receives them. Incomplete rows are refused on save with the reason. Calculated rows stay locked except the Qty. Run `bench migrate` (new Extra check on the component row; Component Kind becomes a list).

## 1.31.0

NXG Configuration Template: the Qty of a component can be typed in the template's Components table, as in a Product Configuration (1.27.0). A typed quantity is kept when the template is saved or recalculated (also at another size); every other component keeps following the calculation. The template remembers the calculated quantity of each row (Calculated Qty) and marks typed rows (Qty Edited). Loading the template into a configuration applies the typed quantities, and a template saved from a configuration brings the quantities typed there. A typed quantity is not reported as "the masters have changed". Rows cannot be added or removed. Run `bench migrate`.

## 1.30.0

Estimate: labour and transport are entered per opening only. The estimate-level Labour Quantity, Labour per Opening, Transport Quantity and Transport per Opening fields (a lump spread over the openings) are removed, so there is one way to price them: the Opening Rates table, with **Apply Rates** to set quantity and rates for all openings, a series or the ticked openings at once. The estimate keeps two read-only totals, Total Labour Rate and Total Transport Amount (the sum of the openings, in the estimate currency). Rows start from the cost sheet with no quantity (an opening with no quantity is priced from the cost sheet as before); a new cost sheet resets the rows that were not typed. Run `bench migrate`.

## 1.29.2

Fix: when Labour or Transport per Opening was changed at the top of the estimate, the openings that followed it were wrongly marked Individual on save. They stay shared now; only a rate typed on the opening itself makes it Individual.

## 1.29.1

Demo data: the Al Marjan Bay Resort estimate gives its first two openings their own labour and transport rates (quantity x rate); its other openings follow the cost sheet. The demo check confirms each own row is quantity x rate.

## 1.29.0

Opening-wise Labour and Transport rates in the estimate. The Opening Rates table now has one row for every opening of the estimate (it is filled in when the estimate is saved and follows the openings), with Labour Quantity, Labour per Opening, Labour Rate, Transport Quantity, Transport per Opening and Transport Amount. Labour Rate = Labour Quantity x Labour per Opening and Transport Amount = Transport Quantity x Transport per Opening, always, in the cost sheet currency (the estimate converts the totals as before). The per-opening rates start from the cost sheet row of the opening's technology and are never written back to it.

- **Individual rates:** type a quantity or rate on an opening and it is marked Individual; later changes to shared rates, a new cost sheet or Apply Rates leave it as it is.
- **Shared rates:** change Labour per Opening or Transport per Opening at the top of the estimate and every opening still on the old shared rate follows; or use **Apply Rates** on the table to set quantity and rates for all openings, one series or the openings you tick. Openings with their own rates are skipped unless you tick Overwrite.
- **Older estimates:** a row that names only a series keeps working for the openings of that series that have no row of their own; an opening's own row comes first, then the series row, then the estimate-wide quantity, then the cost sheet. With no quantity entered the cost sheet prices labour and transport as before.
- Run `bench migrate` after updating (new columns on the Opening Rates table).

## 1.28.1

Demo data shows the newer features: the GGA cost sheet has an Aluminium technology rate; the Al Marjan Bay Resort estimate carries its own Aluminium rate and a contingency amount (entered as a Costing Manager); the first Gulf Tower window configuration has a typed hardware quantity (one spare handle set) that is kept on the approved configuration; the demo check confirms purchase orders carry their BOQ or requirement. Sites that already loaded the demo get the cost sheet rate added the next time the demo is loaded.

## 1.28.0

thinkNXG ERP documents inside the Aluworks modules (see NATIVE_NAVIGATION.md). Each module's sidebar and the workspace list the thinkNXG ERP documents and reports of that module in a section of their own; a document with an Aluworks equivalent (Quotation, Lead, Delivery Note, Quality Inspection, Work Order and so on) has no menu entry. Purchasing documents carry the BOQ and requirement they came from, quotations and sales orders the estimate, work orders the production order, opening and configuration; Connections panels show the links both ways. Opening a thinkNXG ERP document from Aluworks keeps the Aluworks sidebar. The desk, login pages, Help menu, e-mail footer and browser title say thinkNXG and thinkNXG ERP. Run `bench migrate` after updating: the sidebars and dock carry a new date so they are re-imported.

## 1.27.0

Component Qty in a Product Configuration can be typed in. Open a draft configuration and change *Qty* on any row of *Components*; the other columns stay calculated, and rows cannot be added or removed. A typed quantity is kept when the configuration is calculated again (a resize, a rule or rate change, or any save) and when it is reopened or a New Version is made. The row shows *Qty Edited* and the *Calculated Qty* the rules produced, so the difference is visible. Type the calculated value back to return that row to automatic. A typed quantity is matched to its row by element, panel, component kind, profile role, item and description, not by size; if a change to the layout removes that component, the typed value is dropped and a warning says so. Negative quantities are refused. Approved and Superseded configurations remain locked. Quantities of other rows are unaffected, and configurations saved before this release have no edited rows, so they calculate exactly as before.

## 1.26.0

Material technology rate for profiles. Choose *Profile Technology* in *Rate For* and a Material Technology (Aluminium, uPVC or Wood) on a cost sheet rate row, or on an estimate's Material Rate Overrides row, and one rate prices every profile of that technology; no row per profile is needed. Priority for a profile: (1) a Profile override on the estimate; (2) the technology rate (the estimate's own, else the cost sheet's); (3) the cost sheet's rate for the profile as before. Hardware, glass and accessories are not affected. Existing estimates and cost sheets have no technology rows, so they price exactly as before.

## 1.25.3

The estimate fields are now stored as `transport_per_opening` (on the estimate and on its opening rates), matching their label. Estimates made before this release should be re-created or re-saved; no live data is affected.

## 1.25.2

The estimate's starting Transport per Opening now comes from the cost sheet's own Transport per Opening, the same way Labour per Opening works. The separate *Default Transport per Opening (Estimate)* column is removed; a value entered in it is moved to Transport per Opening when that is empty. No change to estimates.

## 1.25.0

Project-specific rates on the Estimate. The cost sheet stays the default; nothing here changes it or another estimate.

- **Material Rate Overrides:** a table on the estimate replaces the cost sheet rate (and optionally the basis) of a profile, hardware item, glass or accessory for this estimate only. Each row shows the cost sheet rate beside the project rate and takes a reason.
- **Labour:** Labour Rate = Labour Quantity x Labour per Opening. Labour per Opening starts from the cost sheet's conversion rate for the estimate's technology and can be changed per estimate.
- **Transport:** Transport Amount = Transport Quantity x Transport per Opening (25 x 4 = 100). Transport per Opening starts from the cost sheet (new field *Default Transport per Opening (Estimate)* on its conversion rates) and can be changed per estimate. Leave a quantity empty to keep pricing from the cost sheet as before, so existing estimates are unchanged.
- **Opening Rates:** a row per opening series (for example MW01) with its own labour and transport quantity and rate, used instead of the estimate's values for those openings.
- **Contingency Amount:** enter a fixed contingency for the estimate; it replaces Contingency % and is spread over the openings in proportion to their direct cost.
- Only a Costing Manager (or an administrator) can change project rates. Totals, the cost sheet lines and the bill of materials recalculate from them whenever the estimate is saved.

## 1.24.0

All approvals now run on native Workflows instead of custom code. Affects NXG Product Configuration, NXG Estimate, NXG Quotation, NXG Project BOQ, NXG Project Budget, NXG Project Revision, NXG BOQ Revision Request and NXG Budget Revision Request. See `docs/APPROVAL_WORKFLOWS.md`.

- One Workflow per document (state field: status), created on install and migrate. Existing statuses are kept, so nothing is migrated.
- Roles, moves and the Purchase Manager's BOQ approval limit are Workflow data (transitions and conditions), not code.
- Actions are recorded as Workflow comments; Workflow Actions go to the next approvers. No workflow email is sent.
- The five hand-built engines, the approval APIs (`approve_configuration`, `approve_estimate`, `submit_estimate`, `reject_estimate`, `request_approval`, `approve_quotation`, the `act` APIs of BOQ, budget and revisions) and the custom approval buttons are removed. Reload and fill actions on the revision requests and *Create Material Request* stay.
- Reject and Revise ask for a reason before the action. BOQ and Budget gain a *Reason for Revision* field.
- A quotation waiting for approval can be sent back to Draft.
- A site that already has its own active Workflow on one of these documents keeps it.

## 1.23.6

Remove Demo Data now removes the demo data. Fixes:

- Documents were committed in batches of twenty, and one that could not be cancelled rolled the whole batch back, so the deletions before it came back. Each document is now committed on its own, with a savepoint around the cancel.
- A document that cannot be cancelled is recorded and removed as it stood; one failing step no longer stops the rest. A second pass picks up documents that were held by a later one. All ledger entries of the demo company are deleted at the end.
- When it finishes it counts what is still on the site and reports it, with the problems found, in the Settings panel. Run from the command line it prints a progress bar and the problems.
- A load or removal that never reports for ten minutes is shown as stopped instead of running for ever, and each job gets its own id, so a job left behind by a restarted worker no longer blocks the next one.

## 1.23.5

Budget revision: a line that is already overspent no longer blocks the whole revision. It may stay as it is or be raised; only lowering a line below what is committed or spent is refused. (A demo revision on project P1 was skipped by this when the Materials line was already below its spend.)

## 1.23.4

Demo load stopped at step 12 with "Duplicate entry ... for key project_name". Each demo BOQ creates an thinkNXG ERP Project named after its sales order, and Remove Demo Data never deleted those Projects, so a second load met the old one. Remove Demo Data now deletes the Projects of the demo company, and Load Demo Data deletes any left behind by an earlier load before it starts, so a site in this state recovers by loading again.

## 1.23.3

Demo load no longer leaves mail in the Email Queue. Muting emails only stops sending while the load runs; the notifications the demo documents raised (for example "Material Request has been received") stayed queued and the scheduler tried to send them to the demo users afterwards, failing with "Please setup default outgoing Email Account". The loader now deletes unsent mail addressed only to the demo users after every step, and the remover does the same. To clear mail already queued on a site: `bench --site <site> execute thinknxg_aluworks.demo.loader.discard_queued_mail`.

## 1.23.2

Demo loader counter. Aluworks Settings shows a progress panel while demo data loads or is removed: a bar with the percentage, step X of Y, the project and action in progress, the demo date, time elapsed and an estimate of the time left, and the last steps done. It also asks the server every four seconds, so it keeps moving when the live channel drops. If the load stops, the panel shows the step it stopped at and the error. A load started from the command line prints a one-line counter.

## 1.23.2

Demo loader: a failure in one of the revision examples is printed as SKIPPED and the load carries on, so the rest of the demo is never cut short by them.

## 1.23.1

Demo data: site labour of 2,400 booked to project P1, tagged with the Project Revision and the Labour budget head, so the Project P&L shows attributed figures by revision and by head; project P2 gets a BOQ revision waiting for approval.

## 1.23.0

Print formats, demo data and lifecycle test (revision phase 6).

- Print formats: NXG Project Revision, NXG BOQ Revision (changed rows, variation summary, approval block) and NXG Budget Revision (changed lines, current against revised, approval block).
- Demo data: project P1 now carries a Project Revision (client variation), a BOQ revision raising the first row by 15 percent under it, and the budget revision proposed from that BOQ revision, each approved by the right role. The demo remover deletes the three new record types; the demo validator checks them.
- A lifecycle test runs from the approved BOQ through a Project Revision, BOQ revision, extra Material Request (only the added quantity), proposed and applied budget revision, a ledger entry tagged with the revision and a Budget Head, and the Project P&L by revision and by head.
## 1.22.0

Revision reports (revision phase 5).

- NXG Project PnL: income, expense, profit and margin from the General Ledger, grouped by Project, Project Revision, Budget Head, Cost Center, Branch or Account, with filters for company, dates, project, revision, head, cost center and account. Entries without the chosen dimension are listed as Unattributed, so the groups always add up to the total and nothing is counted twice. Cancelled entries and period closing vouchers are excluded.
- NXG BOQ Revision Analysis: every BOQ revision with previous and revised totals, increase, decrease, row counts, approval and the budget revision that took it.
- NXG Budget Revision Analysis: per budget line, original, revised, revision change, committed, actual, available and percent used. The original comes from the first applied revision that touched the line.

## 1.21.0

Budget Revision and the Budget Head dimension (revision phase 4).

- New doctype NXG Budget Revision Request (BVR-YYYY-#####): change an approved budget line by line (raise, lower, add a head, or reallocate between heads). Draft, Pending Approval, Applied, Rejected or Cancelled; Management User approves. The budget stays Approved, its revision number rises and its history records the total before and the request.
- Rules: a line cannot fall below what is already committed or spent; a reallocation must net to zero; one open revision per budget; applying refuses a budget that changed after the revision was prepared; an applied revision cannot be deleted or cancelled.
- A BOQ revision only proposes: "Propose Budget Revision" on an applied BOQ revision fills a draft from what the BOQ now justifies, and nothing changes until that draft is approved. BOQ revisions already taken are marked.
- Budget Head is now an Accounting Dimension (GL Entry column budget_head). Actual cost on a project is attributed to the head tagged on the ledger entry, otherwise to the head that owns the account. Materials is never taken from the ledger (its cost is counted from receipts), so nothing is counted twice. Existing entries stay untagged.
- Migration: the first migrate adds the budget_head column to the accounting tables. Try it on staging first.

## 1.20.0

Material reconciliation (revision phase 3).

- New report NXG Material Requirement Variation: per BOQ row, the revised quantity against what is requested, ordered, received and consumed, with To Request, Over Requested, Over Ordered, Surplus Received, Remaining to Receive, Received-Not-Consumed, the value at risk, and a status (Additional to Request, Over Requested, Over Ordered, Surplus Received, Covered, Removed). Items a revision removed stay listed as Removed. Quantities are counted from the Material Request, Purchase Order, Purchase Receipt and Stock Entry rows, not from stored counters.
- A reduction below what is already requested, ordered or received is reported with its value. No Material Request, Purchase Order, Purchase Receipt or Stock Entry is changed. The extra quantity of an increase is raised with the existing Create Material Request button, which asks only for the part not yet requested.
- BOQ form: View, Reconciliation. Revision Request form: View, Procurement Impact shows the effect of a pending revision before it is approved.
- Consumption means stock issued to the project: submitted Stock Entries of type Material Issue or Material Consumption for Manufacture that take stock from a warehouse and put it in none.

## 1.19.0

BOQ Revision Request (revision phase 2).

- New NXG BOQ Revision Request: a reviewed change to an approved BOQ. It lists every BOQ row with previous and revised quantity, rate and amount, and the difference. Rows are matched on the BOQ row, never on position. Each row is classed Added, Modified, Removed or Unchanged. All figures are worked out on the server.
- Summary: previous and revised BOQ total, net variation, increase, decrease, variation percent and a count of each change type.
- Workflow: Draft, Pending Approval, Applied, Rejected, Cancelled. Project Manager, Purchase Manager, Design Engineer or Management User prepares; Management User or Purchase Manager approves. Only one open revision per BOQ. An applied revision is part of the history and cannot be cancelled or deleted; a further revision corrects it.
- Approving applies the change to the BOQ inside one transaction under a lock, adds a history row that links to the revision, and raises the BOQ revision number. The BOQ stays Approved and its Material Requests, Purchase Orders and Receipts are not touched. The BOQ is not reopened to Draft.
- A BOQ that changed after the revision was prepared is not overwritten. A row that already has Material Requests cannot be removed; its quantity can be reduced.
- A revision can be booked to an approved Project Revision. The changed rows carry it, and the Project Revision's material impact becomes the net variation of its applied BOQ revisions.
- Project Revision and BOQ Revision Request buttons now appear on their forms (the Project Revision form script was missing in 1.18.0).

## 1.18.0

Project Revision (revision phase 1).

- New NXG Project Revision: a numbered, approved change of scope under a Project (Draft, Pending Approval, Approved, Rejected, Closed, Cancelled). Numbers are per project, never reused, and taken under a project lock. Only one revision may be open per project. The highest approved revision is marked current.
- Project Revision is registered as an Accounting Dimension, so Purchase, Sales and Journal lines and GL Entry carry `project_revision`. Existing ledger rows stay untagged.
- Posting guard on Material Request, Purchase Order/Receipt/Invoice, Stock Entry, Sales Order/Invoice, Delivery Note, Journal Entry, Payment Entry and the NXG Project BOQ and Budget: a header revision fills blank lines, a revision of another project is refused, and only an approved revision may be used (a closed one still takes Journal Entries).
- A revision with a BOQ, budget or ledger entry cannot be cancelled or deleted.
- NXG Project BOQ and NXG Project Budget gain a Project Revision link.

## 1.17.0 - Project budget variance reports and dashboard
- **NXG Budget Variance** report (Procurement): original budget, approved changes, revised budget, committed, actual, variance (revised budget minus actual), variance %, over-budget amount, estimate to complete, forecast cost and forecast variance, with an alert per row (On track, Near limit, Forecast overrun, Over budget). Group by **Project**, **Category** (materials, labour, subcontract, installation, transport, overheads, other) or **Budget Head**; filter by company, project, status, category, and rows needing attention. Original budget and approved changes show in the Project view, where they come from the budget's revision history.
- **NXG Budget Monthly Actual** report: actual cost per month from Purchase Receipts and cost postings, a running total and the share of the revised budget used, with a chart.
- **Estimate to complete** is the commitments on open orders plus the unspent, uncommitted part of the budget scaled by the work still to do (100 minus the Project's percent complete). Forecast cost is actual plus estimate to complete.
- Workspace: three cards (Projects Over Budget, Projects Needing Budget Attention, Budget Overruns) and two charts (Budget vs Actual by Project and by Category).
- No existing figure or report changes. Run `bench --site <site> migrate` to update.

## 1.16.3 - Demo load creates a selling Price List when the site has none
- The demonstration load stopped at the first quotation on a site with no enabled selling Price List in AED, leaving a partial dataset. It now creates "Standard Selling AED" first when no such list exists; an existing list is used as it is.
- Run `bench --site <site> migrate` to update. On a site with a partial demo, remove the demo data and load it again.

## 1.16.2 - Project BOQs and Project Budgets in Quick Access
- The Aluworks workspace Quick Access now has cards for **Project BOQs** and **Project Budgets**, next to Material Requirements.
- Run `bench --site <site> migrate` to update.

## 1.16.1 - Removing the demonstration data also removes its BOQs and budgets
- **Fix**: the 1.15.2 change that makes the demonstration data remove its NXG Project BOQ and NXG Project Budget records had not taken effect, so a removal left them behind and shifted the order in which other records were removed. Removal now deletes the budgets and BOQs first.
- Run `bench --site <site> migrate` to update. To get the BOQ and budget demo records on a site that already has the demo data, remove the demo data in Aluworks Settings and load it again.

## 1.16.0 - Opening Series on the estimate and BOQ
- **NXG Estimate**: the Openings table has an **Opening Series** column and the Materials table carries the series of each opening. The value comes from the project opening, which takes it from the NXG Site Survey opening, so it follows a survey revision when the estimate is recalculated. The heading of each group of materials shows it in brackets after the opening, for example "(MW01-W-01, Series MW01)".
- **NXG Estimate Sheet** prints a Series column in the Openings table and the series in brackets in each Materials heading. **NXG BOQ** prints a Series column.
- Only the display changes: quantities, rates, wastage, totals and pricing are as before. A patch fills the series on existing estimates (nothing else is written, and submitted estimates stay as they were).
- Run `bench --site <site> migrate` to update.

## 1.15.2 - BOQ and budget in the demonstration data
- The UAE demonstration dataset now takes its four main projects through the BOQ: the Material Requirement shortage goes into an NXG Project BOQ, which is reviewed and approved, raises the Material Request, and is followed through Purchase Order and Purchase Receipt to Completed. Each also has an approved NXG Project Budget created from the BOQ, refreshed after receipt. The fifth project still raises its Material Request directly, as before.
- Removing the demonstration data also removes its BOQs and budgets.
- Run `bench --site <site> migrate` to update. Existing demo data is unchanged; remove and reload it to get the BOQ and budget records.

## 1.15.1 - End-to-end test and BOQ/budget guide
- New end-to-end test: requirement, BOQ, approval, Material Request, order, two receipts, budget cost monitoring and both reports, checked in one run.
- New `docs/PHASE11_BOQ_BUDGET.md` (rules, roles, deployment, a staging check list, known limits) and a BOQ, purchasing and project budget section in the user manual.
- **Fix** found by the end-to-end test: a Purchase Order rounds quantities to its own precision (3.625 became 3.62), so a BOQ row could never reach Received and the BOQ never reached Completed. A row now counts as received within 0.01 of its quantity.

## 1.15.0 - BOQ and budget reports, dashboard and print formats (phase 6)
- **Reports**: **NXG BOQ Procurement Status** (every BOQ row with its requested, ordered, received, to-request and outstanding quantities, filterable by company, project, BOQ, item and status) and **NXG Budget vs Actual** (every budget line with budget, committed, actual, balance, % used and an OK / Warning / Over budget state, a totals summary and a chart by head; filter to only lines at or over the warning level). Both are under Procurement in the workspace.
- **Dashboard**: new Number Cards (BOQs Awaiting Approval, BOQs Ready for Material Request, Budgets Awaiting Approval, Approved Budgets) and Charts (BOQs by Status, Budgets by Status) on the Aluworks workspace.
- **Print formats**: **NXG Project BOQ** (items with source, quantities, rate and amount, a procurement table, and prepared / checked / approved signatures) and **NXG Project Budget** (lines by head with committed, actual, balance and % used, revisions and signatures).
- Run `bench --site <site> migrate` to update.

## 1.14.0 - Budget cost monitoring (phase 5)
- An **approved budget** now shows **Committed**, **Actual**, **Balance** and **% Used** on every line, and in the totals.
  - **Materials**: committed is the part of open Purchase Orders not yet received; actual is the value received on Purchase Receipts (returns reduce it). Both are tied to the BOQ rows through their Material Requests, and shown on the line of the item group. A Material Request is never counted as cost.
  - **Other heads** that have an Expense Account: actual is the cost posted to that account for the Project; committed is the unbilled value of open service Purchase Orders on the Project.
  - A head with several lines shares its cost across them in proportion to their budgets.
- Costs are recomputed (never added to) when a Purchase Order, Purchase Receipt, Purchase Invoice or Journal Entry is submitted or cancelled, and once a day, and with **Refresh Costs** on the budget.
- **Warnings**: the budget form flags lines at or over the warning level (default 80%). Before a Purchase Order is submitted, it is checked against the head it spends on: **Warn** shows a message; **Block** stops the submit unless a Management User or Accounts Manager submits it. Orders for a project with no approved budget are left alone.
- A fault while refreshing costs is logged and never stops a purchase.
- Run `bench --site <site> migrate` to update. To track a service head, set its Expense Account on the Budget Head and tag the postings with the Project.

## 1.13.1 - Budget lines from the estimate cost breakdown
- **Create Budget** now also adds Fabrication, Labour, Installation, Transport, Overhead and Contingency lines from the cost totals of the BOQ's estimate (amounts in company currency; a zero total adds no line). Each has its own budget head and is marked Source = Estimate.
- **Update from BOQ** refreshes the Estimate lines as well as the BOQ lines, so a recalculated estimate flows into an editable budget. Manual lines are still never touched, and a line with cost already booked is set to zero rather than deleted.
- Materials still come from the BOQ (what is left to buy), not from the estimate's full material cost.
- Run `bench --site <site> migrate` to update.

## 1.13.0 - NXG Project Budget (phase 4)
- New **NXG Budget Head** (Materials, Labour, Subcontract, Installation, Transport, Overheads, Other; an optional expense account) and **NXG Project Budget** (numbered PBG-YYYY-#####), one open budget per Project.
- **Create Budget** on an approved BOQ builds a Draft budget with one Materials line per item group, taken from the BOQ amounts. Add labour, installation, transport and other lines by hand. **Update from BOQ** refreshes only the BOQ lines (a line with cost already booked is set to zero, not deleted) and never touches manual lines.
- Review and approval: Project Manager, Costing Manager or Accounts User prepares, Accounts User sends for approval, Management User approves; Reject needs a reason. Lines freeze after review; **Revise** reopens an approved budget as a Draft with a logged reason and the previous total. A budget can be Closed, which frees the project for a new one.
- Each line has Committed, Actual and Balance columns and the budget a warning level (default 80%). They fill in when cost monitoring arrives in the next release; until then they stay at zero.
- Run `bench --site <site> migrate` to update.

## 1.12.0 - NXG Project BOQ (phase 3: approval, Material Requests, procurement tracking)
- **Review and approval**: Draft, Send for Review, Send for Approval, Approve, with Reject (a reason is required) and Reopen. The Design Engineer, Project Manager or Purchase Manager prepares, the Project Manager sends for approval, and a Management User approves. A Purchase Manager may approve a BOQ up to the new setting **BOQ Amount a Purchase Manager May Approve** in NXG Aluworks Settings (0 = Management User only). Every item must have a rate before approval. Who prepared, checked and approved is recorded.
- Rows are frozen once a BOQ leaves Review. **Revise** (reason required) reopens an approved BOQ as a Draft, raises the revision number and logs who revised it and the previous total. A BOQ with live Material Requests cannot be revised or cancelled.
- **Create Material Request** on an approved BOQ makes one draft Purchase Material Request for the quantity of each row not already on a live request. A second click makes nothing; a cancelled or stopped request gives its quantity back. A Material Request tied to a BOQ cannot take more than the BOQ quantity, and only from an approved BOQ.
- **Tracking**: each row shows Requested, Ordered (Purchase Orders) and Received (Purchase Receipts) quantities and a status, counted from the documents each time they change, never added up. The BOQ moves to Material Request Created, Partially Procured and Completed on its own.
- New Custom Fields: Material Request `nxg_boq`, Material Request Item `nxg_boq_item`. thinkNXG ERP itself is not changed.
- Run `bench --site <site> migrate` to update. Not in this release: email notice on approval.

## 1.11.0 - NXG Project BOQ (phase 2: shortage-driven bill of quantities)
- New **NXG Project BOQ** (module Aluworks Procurement, numbered BOQ-YYYY-#####): the materials still to buy for a project. **Get Materials** (or **Create BOQ** on a planned Material Requirement) fetches only the shortage not yet requested, one row per item and warehouse, with a source row recording which requirement and quantity fed it.
- Add items by hand and an **Additional Qty** (wastage, spares) on any row. The shortage itself is read from the Material Requirement and never typed. Row type shows Material Requirement, Mixed or Manual Addition.
- Rates come from the Item: last purchase rate, then valuation rate, then the buying Item Price, then the Cost Sheet accessory rate. A rate you type is kept and marked Manual. Rows without a rate are counted on the BOQ.
- **Refresh Shortage** lists what changed in the requirements (new, changed, no longer needed) and applies only the lines you tick. Manual rows and additional quantities are never changed.
- A Material Requirement can sit in one open BOQ only, and once it does its own Request Shortage is blocked: Material Requests for it come from the BOQ.
- The thinkNXG ERP Project of the Sales Order is linked to the BOQ and created from the order when it has none.
- Roles: Design Engineer, Project Manager, Purchase Manager and Management User edit; others read.
- Run `bench --site <site> migrate` to update. Review, approval, Material Request creation, budgets and reports follow in the next releases.

## 1.10.0 - Opening descriptions and Create Quotation
- **NXG Estimate**: each opening has an editable Description. It is kept when the estimate is recalculated, printed under the opening on the Estimate Sheet and in a Description column on the NXG BOQ, and it is the starting text of the quotation line.
- **NXG Quotation**: the Description of each opening is editable in the table. Your text is kept when the quotation is saved again, and it prints on the NXG Quotation.
- **Create Quotation** on an approved estimate opens a new quotation for its enquiry and estimate (the estimate is not changed). If quotations for the estimate already exist, they are listed and a further one is created only after you confirm. Enquiry, Estimate and Quotation stay linked; the quotation keeps its number and workflow, and can be edited before it is submitted.
- Existing records are unchanged. Run `bench --site <site> migrate` to update.

## 1.9.1 - Estimate materials grouped by configuration
- The Materials table on the Estimate form shows a heading row for each NXG Product Configuration Title; rows without a configuration sit under "Materials without a configuration". The NXG Product Configuration Title column stays in the table view.
- The printed NXG Estimate Sheet lists the Bill of Materials the same way: a heading per configuration (with its opening number), its materials under it, and a subtotal. Totals, tax and the grand total are unchanged.
- Run `bench --site <site> migrate` to update.

## 1.9.0 - Site Survey revisions
- A submitted NXG Site Survey stays locked. To add or change measurements use **Actions > Revise**: the survey is cancelled and a revised draft (amended from it) is opened in one step. Its opening numbers are kept, and the project openings stay Superseded until the revision is submitted, when they update (revision number +1).
- The size and quantity of a Project Opening that came from a survey can no longer be edited on the opening itself; revise the survey instead. Openings created by hand are unchanged.
- Run `bench --site <site> migrate` to update.

## 1.8.1 - Material requirement fix and demo data update
- **Fix**: a Material Requirement could refuse a sales order with "The materials no longer match the approved estimate" when the estimate had the same material in several openings (estimates keep materials per opening since 1.8.0). The check now adds the rows of each material before comparing. Nothing else changes.
- **UAE demo data**: the survey now uses an Opening Series per project (GGA01, GGA02 and so on) and the numbers are generated (for example GGA01-W-01, GGA01-D-01, GGA02-SF-01), so the project openings, configuration titles, components and estimate materials show the new numbering. Demo estimates carry the finish rates, and a configuration template, **GGA Sliding Window Standard**, is created from the first Al Reem Tower window. Remove Demo Data removes the template as well. The Frame rules of the demo systems now show LM and PERIMETER: gap foam is `ceil(LM / 4)` and backer rod is `PERIMETER` (the same quantities as before).
Run `bench --site <site> migrate` to update.

## 1.8.0 - Opening Series and generated opening numbers
- **Site Survey**: each measured opening has an **Opening Series** (for example MW01, not unique) beside its Category. The Opening number is generated as `<series>-<category code>-<nn>`, for example MW01-W-01, MW01-W-02, MW01-D-01, MW02-W-01. The sequence restarts for every combination of series and category and continues after the openings the enquiry already has. Category codes: Window W, Door D, Partition P, Curtain Wall CW, Structural Glazing SG, Shopfront SF, Louver L, Railing R, Shower Enclosure SE, Custom Fabrication CF. A number is never changed by saving again or by amending the survey; it is renumbered only when its series or category is changed, or when a copied row repeats a number. Without a series the opening reference can still be typed.
- **Project Opening**: created from the survey with the Opening Series, the generated number and the survey row it came from (**Source Survey Row**). The number is read-only once the opening comes from a survey and later survey revisions keep it.
- **Product Configuration**: the title continues to be the opening number plus the version (MW01-W-01 v1) and is always taken from the Project Opening.
- **Components**: each row carries the **Configuration Title**. Existing configurations are filled in by a patch.
- **Estimate materials**: new **Opening** and **NXG Product Configuration Title** columns. The materials of each opening are grouped together in the order of that configuration's Components table (profiles, then the finish rows that coat them, glass, hardware, accessories as the components list them), instead of one merged list. Quantities are still multiplied by the opening quantity and the totals do not change. The unpriced count still counts each material once.
Run `bench --site <site> migrate` to update. Estimates made earlier keep their merged materials until they are recalculated.

## 1.7.3 - Estimate Sheet print: Finish Type and Finish Rate only
- The Bill of Materials table of the **NXG Estimate Sheet** print format shows only Finish Type and Finish Rate; the colour finish, rate basis and rate source columns added in 1.7.2 are removed from the print (the estimate form and the report keep them).
Run `bench --site <site> migrate` to update.

## 1.7.2 - Finish columns on the printed Estimate Sheet
- The Bill of Materials table of the **NXG Estimate Sheet** print format now has NXG Colour Finish, Finish Type, Finish Rate, Finish Rate Basis and Finish Rate Source columns, as in the Materials table and the Bill of Materials report.
Run `bench --site <site> migrate` to update.

## 1.7.1 - Finish columns in the Estimate Bill of Materials report
- **NXG Estimate Bill of Materials** now has NXG Colour Finish, Finish Type, Finish Rate, Finish Rate Basis and Finish Rate Source columns, matching the Materials table of the estimate.
Run `bench --site <site> migrate` to update.

## 1.7.0 - Finish and finish rate in the Estimate materials table
- The Materials table of an Estimate now shows **NXG Colour Finish**, **Finish Rate**, the rate basis, the finish type and where the rate came from (cost sheet and profile type), against each row it applies to.
- It appears on the profile rows the finish coats and on the Finish rows. Glass, hardware, accessories, gaskets, steel reinforcement and profiles that carry their own finish are not given a finish rate.
- The rate is the one the cost sheet applies (the profile-type rate when there is one, otherwise the all-profile-types rate), in the estimate currency, and is the same one the configuration's Components table shows. Quantities, rates and amounts are unchanged.
- The same profile in two finishes appears as two rows.
- An estimate follows the cost sheet and the approved configurations when it is saved; when the approved configuration or its finish has changed, the estimate says so and recalculates on save. Cost sheets are locked once submitted, so a changed rate means choosing the new sheet on the estimate.
Run `bench --site <site> migrate` to update.

## 1.6.0 - Elevation diagram in the Estimate openings table
- New **Elevation Diagram** column in the Openings table of an Estimate: a 32 x 32 px thumbnail (aspect ratio kept) of the elevation of the row's Product Configuration, with panel numbers and opening directions.
- Hover a thumbnail for a larger preview (up to 320 px, white background) beside it. It closes when the pointer leaves the thumbnail and preview, when the page scrolls, and when the page changes; it opens again only when you hover a thumbnail.
- The drawing is built from the geometry stored on the configuration, the same source as the configuration form and the Configuration Sheet print, so numbering and directions always match. Rows without a configuration show no thumbnail.
Run `bench --site <site> migrate` to update.

## 1.5.2 - Elevation and checks on the Configuration Sheet print
- The **NXG Configuration Sheet** print format now shows an **Elevation and Checks** block under the header: the elevation drawing (panels, opening directions) beside the component count, unresolved count, profile length, glass area, the check result (Passed, Passed with warnings, or the number unresolved) and any warnings. The component table follows.
- The drawing is built from the geometry stored with the configuration, so it matches the form and works for approved and superseded versions.
Run `bench --site <site> migrate` to update.

## 1.5.1 - Linear metre and perimeter in calculation rules
- Rule formulas can use **LM** (linear metre of one opening, (W + H) / 1000) and **PERIMETER** (2 x (W + H) / 1000), both in metres. The estimate multiplies by the number of identical openings, so LM gives the total linear metre: 1200 x 1000 mm, quantity 5 gives 11.00 m, and the perimeter of one opening is 4.40 m.
- Use them on an Accessory line, for example gaskets and fasteners with quantity `LM`, and silicone with quantity `PERIMETER / 4`.
Run `bench --site <site> migrate` to update.

## 1.5.0 - Reusable product configuration templates
- New **NXG Configuration Template** (Configurator): a saved configuration with its product system, series, layout, colour / finish, glass, overall size, panel sizes and panel type changes, and the component structure (profile types, sizes, quantities, finishes and finish rates).
- On a Product Configuration, **Template** menu: **Load Configuration Template** (pick from the saved list), **Save as New Template** and **Update Template**. Loading fills the form, shows the components calculated now and marks the configuration as loaded from the template. Change anything, then save: the usual validation, recalculation and finish rates apply, and the template is never altered.
- On a template: **New Configuration** (create one for an opening, optionally with another size, finish or glass), **Duplicate** and **Rename**; delete and disable work as on any record. Deleting a template keeps the configurations made from it.
- A template is checked with the configuration engine every time it is saved, so it always describes a configuration that works. If masters or calculation rules have changed since it was saved, loading tells you the components differ.
Run `bench --site <site> migrate` to update.

## 1.4.0 - Finish rates in the configuration Components table
- Every profile row of an NXG Product Configuration now shows its finish, finish type, finish rate, basis and where the rate came from. The rate is the newest submitted cost sheet's: the row for the profile's type if the sheet has one, otherwise the row for all types. Defaults, individual edits and bulk changes made on the sheet all flow through.
- Profiles with no finish, and gaskets and reinforcement, show no finish rate. A profile that already carries its own finish shows that finish, marked as not charged. Mill finish shows a zero rate.
- A draft or configured configuration shows today's rates when opened; an approved configuration keeps the rates it was approved with.
- The same lookup prices the estimate, so the rate shown against a profile is the rate the estimate charges.
Run `bench --site <site> migrate` to update.

## 1.3.0 - Default finish rates and finish rates by profile type
- NXG Colour Finish has a **Default Rate** and **Default Basis** (per kg or per metre).
- A new NXG Cost Sheet starts with a Finish Rates row for every finish that has a default rate. Mill finish needs no coating and is left out. **Load Default Finish Rates** adds the rows that are missing on a draft sheet and keeps what is already there.
- Each Finish Rates row now shows the finish type and has an optional **Profile Type** (frame, sash, mullion and so on). A row for a profile type is used for that type; a row with no profile type applies to every other type. The estimate shows one finish line per profile type.
- **Bulk Change Finish Rates** on the draft cost sheet: choose a finish type and/or profile type, then set a rate, increase or decrease by a percentage, or reset to the default rates. For a profile type it can add the missing rows, starting from the all-types rate. Any row can still be edited by hand.
- Existing cost sheets and estimates are unchanged.
Run `bench --site <site> migrate` to update.

## 1.2.0 - Finished goods stock
Every opening of a production order can now be received into stock as its own finished item, with the cost of the materials it used.
- Production Order > Actions > Receive Finished Goods (once every opening is Ready) drafts one Manufacture stock entry per opening. Each consumes that opening's share of the materials (shared by quantity and area) and receives the item `FG-<sales order>-<opening>` into the Finished Goods Warehouse. Submit the entries to put the openings in stock.
- New Work in Progress Warehouse on the order: Issue Stock then transfers the materials there instead of expensing them, so their cost carries into the finished goods. Without it, Issue Stock behaves as before. If a plain Material Issue was already made, the receipt is refused rather than counting the materials twice.
- Dispatch: once the finished goods are in stock, the Delivery Note delivers the finished item (same quantity and price) from the Finished Goods Warehouse.
- New report: Finished Goods Stock (produced, delivered, in stock, unit cost and value per opening).
Existing orders and their documents are unchanged. Run `bench --site <site> migrate` to update.

## 1.1.0 - Estimate cost engine: sections, item cost sheets, revisions and totals
Estimates now build up Project > Estimate > Sections > Items > Cost Sheet lines > totals from one calculation, so the screen, reports, quotation and print format always agree.
- Cost build-up covers material (profile, glass, hardware, accessories, finish, wastage), fabrication, labour, installation, transport, contingency, overhead, margin and tax. Every rate comes from the NXG Cost Sheet; nothing is fixed in code.
- New per-item cost lines (NXG Estimate Item Cost) and per-section totals (NXG Estimate Section); sections follow the opening's building.
- Estimate workflow: Draft, Costed, Submitted, Approved, Rejected, Superseded. Submitted and approved estimates are locked and keep a snapshot of the inputs used.
- New Version creates a revision with a reason and never changes the approved estimate; Compare shows what moved between versions.
- Estimate summary with a cost-breakdown bar; new reports: Estimate Cost Breakdown, Section Summary, Cost Sheet Lines and Revision Comparison. The print format shows sections, contingency, tax and the grand total.
- Existing estimates are kept as they were: migrate fills in sections and sets the grand total, without recalculating or unlocking anything.
Run `bench --site <site> migrate` to update.

## 1.0.7 - Delete with Linked Documents also removes finished work
Enquiry > Actions > Delete with Linked Documents now removes an enquiry at any stage, up to a completed project: finished inspections, dispatched notes, started installation jobs, handed-over e-invoice records, fixed snags, released production orders and cutting plans, used offcuts and worked service requests. The thinkNXG ERP documents that came from it (Sales Order, Delivery Note, invoices, payments, purchase documents) are cancelled and deleted with their ledger entries. These guards stay in force for every ordinary delete; they are lifted only inside this action, which is for System Manager and thinkNXG Administrator, asks for confirmation and is all or nothing.

## 1.0.6 - Delete an enquiry with its linked documents
Enquiry > Actions > Delete with Linked Documents (System Manager, thinkNXG Administrator) cancels the submitted site surveys and cost sheets that depend on the enquiry, then deletes the openings, surveys, configurations, estimates and quotations with it. All or nothing. thinkNXG's own "Delete All" stops at the first submitted document. API: `thinknxg_aluworks.api.cleanup.delete_enquiry_with_linked`.

## 1.0.5 - Company deletion reaches every transaction
NXG Snag and NXG Stock Reservation now carry the company of their installation job or material requirement, so thinkNXG ERP's Transaction Deletion Record removes them together with the rest of the company's data. Existing rows are filled in on migrate. Masters (product systems, profiles, finishes, rules and templates) are shared across companies and are left in place.

## 1.0.4 - Remove Demo Data
Aluworks Settings > Demo > Remove Demo Data cancels and deletes every document of the demo company and the demo masters and users, as a background job. API: `thinknxg_aluworks.api.demo.remove_demo_data`. The demo can then be loaded again.

## 1.0.3 - Load Demo Data button
Aluworks Settings has a Demo > Load Demo Data button (System Manager and thinkNXG Administrator) that runs the demo load as a background job with live progress. API: `thinknxg_aluworks.api.demo.load_demo_data` and `demo_status`.

## 1.0.2 - UAE demonstration dataset
A complete, interconnected demo for a Dubai fabricator: ten projects from enquiry to warranty and service, loaded through the application's own services on a simulated clock. Command `bench --site <site> execute thinknxg_aluworks.demo.loader.load_demo`; checks with `thinknxg_aluworks.demo.validate.run`. See docs/DEMO_DATA.md.

## 1.0.1 - QA on thinkNXG ERP v16
First full run on a live site. Sidebar and Dock exports for the v16 desk; thinkNXG branding of stock names, logos and support link; currency-aware quotation rounding; tax rows on the thinkNXG ERP Quotation; shortage no longer overstated by purchase rounding; print formats corrected and force-reloaded on upgrade; go-live, calculation-rule and layout-editor fixes.

## 1.0.0 - Phase 10
Dashboards (9 Number Cards, 6 charts) on the workspace; opening trace (form button, report, API); Go-Live Check report; user manual, permission matrix, changelog.

## 0.9.0 - Phase 9
Warranty terms, warranties and service requests; per-country VAT templates; e-invoice readiness and handler hook.

## 0.8.0 - Phase 8
QC templates and inspections with production and dispatch gates; dispatch notes; installation jobs, snags, handover.

## 0.7.0 - Phase 7
Production orders, stage tracking, cutting plans.

## 0.6.0 - Phase 6
Material requirements, procurement and stock planning.

## 0.5.0 - Phase 5
Quotations and sales conversion.

## 0.4.0 - Phase 4
Estimation, BOQ and costing.

## 0.3.1 / 0.3.0 - Phase 3
Interactive drawing editor; product library and configurator.

## 0.2.0 - Phase 2
CRM, enquiries, site survey.

## 0.1.0 - Phase 1
Foundation, roles, settings, product masters.
