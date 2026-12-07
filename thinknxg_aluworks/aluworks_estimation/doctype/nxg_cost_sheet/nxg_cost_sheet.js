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
  },
  company(frm) {
    if (frm.doc.company && !frm.doc.currency) {
      frappe.db.get_value("Company", frm.doc.company, "default_currency").then((r) => frm.set_value("currency", (r.message || {}).default_currency));
    }
  },
});
