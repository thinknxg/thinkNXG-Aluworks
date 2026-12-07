function nxg_est_sheet_defaults(frm) {
  if (!frm.doc.cost_sheet) return Promise.resolve();
  return Promise.all([
    frappe.db.get_value("NXG Cost Sheet", frm.doc.cost_sheet, ["overhead_percent", "margin_percent"]),
    frappe.call({ method: "thinknxg_aluworks.api.estimation.fetch_conversion_rate", args: { cost_sheet: frm.doc.cost_sheet, estimate_date: frm.doc.estimate_date } }),
  ]).then(([vals, rate]) => {
    const v = vals.message || {};
    frm.set_value("overhead_percent", v.overhead_percent || 0);
    frm.set_value("margin_percent", v.margin_percent || 0);
    const r = rate.message || {};
    if (r.rate) frm.set_value("conversion_rate", r.rate);
    else frappe.show_alert({ message: __("No exchange rate from {0} to {1}. Enter the conversion rate yourself or add a Currency Exchange record.", [r.from_currency, r.to_currency]), indicator: "orange" });
  });
}

frappe.ui.form.on("NXG Estimate", {
  refresh(frm) {
    const locked = ["Approved", "Superseded"].includes(frm.doc.status);
    frm.set_intro("");
    if (!frm.is_new()) {
      if (locked) frm.set_intro(__("This estimate is {0} and locked. Use New Version to change it.", [frm.doc.status.toLowerCase()]), "blue");
      else if (frm.doc.unpriced_count) frm.set_intro(__("{0} lines have no rate, so this estimate stays in Draft and cannot be approved. See the warnings below.", [frm.doc.unpriced_count]), "orange");
      else if (frm.doc.status === "Costed") frm.set_intro(__("Every line is priced. Review the totals, then approve."), "green");
      if (frm.doc.status === "Costed" && !frm.is_dirty()) {
        frm.add_custom_button(__("Approve"), () => frappe.call({ method: "thinknxg_aluworks.api.estimation.approve_estimate", args: { estimate: frm.doc.name }, freeze: true })
          .then(() => frm.reload_doc())).addClass("btn-primary");
      }
      frm.add_custom_button(__("New Version"), () => frappe.call({ method: "thinknxg_aluworks.api.estimation.new_version", args: { estimate: frm.doc.name } })
        .then((r) => { frappe.model.sync(r.message); frappe.set_route("Form", "NXG Estimate", r.message.name); }), __("Actions"));
      frm.add_custom_button(__("Enquiry"), () => frappe.set_route("Form", "NXG Enquiry", frm.doc.enquiry), __("View"));
      frm.add_custom_button(__("Bill of Materials"), () => frappe.set_route("query-report", "NXG Estimate Bill of Materials", { estimate: frm.doc.name }), __("View"));
    }
    frm.toggle_enable(["cost_sheet", "estimate_date", "conversion_rate", "overhead_percent", "margin_percent", "notes"], !locked);
  },
  enquiry(frm) {
    if (!frm.doc.enquiry || frm.doc.cost_sheet) return;
    frappe.db.get_value("NXG Enquiry", frm.doc.enquiry, "company").then((r) => {
      const company = (r.message || {}).company;
      if (!company) return;
      frappe.call({ method: "thinknxg_aluworks.api.estimation.default_cost_sheet", args: { company, estimate_date: frm.doc.estimate_date } }).then((res) => {
        if (res.message) frm.set_value("cost_sheet", res.message.name);
      });
    });
  },
  cost_sheet(frm) { nxg_est_sheet_defaults(frm); },
  estimate_date(frm) {
    if (!frm.doc.cost_sheet) return;
    frappe.call({ method: "thinknxg_aluworks.api.estimation.fetch_conversion_rate", args: { cost_sheet: frm.doc.cost_sheet, estimate_date: frm.doc.estimate_date } })
      .then((r) => { if ((r.message || {}).rate) frm.set_value("conversion_rate", r.message.rate); });
  },
  setup(frm) {
    frm.set_query("cost_sheet", () => ({ filters: { docstatus: 1, company: frm.doc.company || undefined } }));
  },
});
