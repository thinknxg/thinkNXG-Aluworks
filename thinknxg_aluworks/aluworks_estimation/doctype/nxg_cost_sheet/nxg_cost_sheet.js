function nxg_finish_change(frm, args, announce) {
  const rows = (frm.doc.finish_rates || []).map((r) => ({ colour_finish: r.colour_finish, profile_role: r.profile_role || "", rate_basis: r.rate_basis, rate: r.rate }));
  return frappe.call({
    method: "thinknxg_aluworks.api.estimation.bulk_change_finish_rates",
    args: Object.assign({ rows: rows }, args),
    freeze: announce,
  }).then((r) => {
    const res = r.message || {};
    frm.clear_table("finish_rates");
    (res.rows || []).forEach((x) => frm.add_child("finish_rates", { colour_finish: x.colour_finish, finish_type: x.finish_type, profile_role: x.profile_role, rate_basis: x.rate_basis, rate: x.rate }));
    frm.refresh_field("finish_rates");
    if (res.rows && (res.added || res.changed)) frm.dirty();
    if (announce) frappe.show_alert({ message: __("{0} rows changed, {1} added", [res.changed || 0, res.added || 0]), indicator: "green" });
  });
}

function nxg_finish_dialog(frm) {
  const d = new frappe.ui.Dialog({
    title: __("Bulk Change Finish Rates"),
    fields: [
      { fieldname: "finish_type", fieldtype: "Select", label: __("Finish Type"), options: "\nPowder Coating\nAnodizing\nLamination\nPaint\nWood Polish\nWood Stain", description: __("Blank changes every finish type") },
      { fieldname: "profile_role", fieldtype: "Select", label: __("Profile Type"), options: "\nFrame\nSash\nMullion\nTransom\nInterlock\nTrack\nBead\nCover Profile\nAdapter\nStile\nRail\nMoulding\nOther", description: __("Blank changes every row. A profile type changes only its own rows.") },
      { fieldname: "mode", fieldtype: "Select", label: __("Action"), reqd: 1, default: "Increase by %", options: "Set Rate\nIncrease by %\nDecrease by %\nReset to Default Rate" },
      { fieldname: "value", fieldtype: "Float", label: __("Value"), depends_on: "eval:doc.mode!='Reset to Default Rate'", description: __("A rate, or a percentage") },
      { fieldname: "rate_basis", fieldtype: "Select", label: __("Basis"), options: "\nPer Kg\nPer Metre", depends_on: "eval:doc.mode=='Set Rate'", description: __("Blank keeps each row's basis") },
      { fieldname: "add_missing", fieldtype: "Check", label: __("Add rows for this profile type where missing"), default: 1, depends_on: "eval:doc.profile_role" },
    ],
    primary_action_label: __("Apply"),
    primary_action(v) {
      d.hide();
      nxg_finish_change(frm, { mode: v.mode, value: v.value || 0, finish_type: v.finish_type, profile_role: v.profile_role, rate_basis: v.rate_basis, add_missing: v.profile_role && v.add_missing ? 1 : 0 }, true);
    },
  });
  d.show();
}

frappe.ui.form.on("NXG Cost Sheet", {
  refresh(frm) {
    if (frm.doc.docstatus === 0 && !frm.is_new()) {
      frm.add_custom_button(__("Add Missing Rates from Masters"), () => {
        frappe.confirm(
          __("Adds a row for every profile, hardware item and glass specification that has none, using the reference rate on its master. Those rates are assumed to be in {0}. Continue?", [frm.doc.currency || ""]),
          () => frappe.call({ method: "thinknxg_aluworks.api.estimation.fill_missing_rates", args: { cost_sheet: frm.doc.name }, freeze: true })
            .then((r) => { frappe.show_alert({ message: __("{0} rows added", [(r.message || {}).added || 0]), indicator: "green" }); frm.reload_doc(); })
        );
      }, __("Rates"));
    }
    if (frm.doc.docstatus === 1) {
      frm.add_custom_button(__("Estimates"), () => frappe.set_route("List", "NXG Estimate", { cost_sheet: frm.doc.name }), __("View"));
    }
    if (frm.doc.docstatus === 0) {
      frm.add_custom_button(__("Load Default Finish Rates"), () => nxg_finish_change(frm, { mode: "Add Missing" }, true), __("Finish Rates"));
      frm.add_custom_button(__("Bulk Change Finish Rates"), () => nxg_finish_dialog(frm), __("Finish Rates"));
      if (frm.is_new() && !(frm.doc.finish_rates || []).length && !frm.__finish_defaults_loaded) {
        frm.__finish_defaults_loaded = true;
        nxg_finish_change(frm, { mode: "Add Missing" }, false);
      }
    }
  },
  company(frm) {
    if (frm.doc.company && !frm.doc.currency) {
      frappe.db.get_value("Company", frm.doc.company, "default_currency").then((r) => frm.set_value("currency", (r.message || {}).default_currency));
    }
  },
});
