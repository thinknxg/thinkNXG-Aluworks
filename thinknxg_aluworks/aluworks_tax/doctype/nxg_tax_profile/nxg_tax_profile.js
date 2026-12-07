frappe.ui.form.on("NXG Tax Profile", {
  refresh(frm) {
    if (frm.is_new() || frm.is_dirty()) return;
    frm.add_custom_button(__("Set Up VAT Templates"), () =>
      frappe.confirm(__("Create the VAT accounts and the standard, zero-rated, exempt and purchase templates for {0}? Existing ones are kept.", [frm.doc.company]), () =>
        frappe.call({ method: "thinknxg_aluworks.api.tax.setup_company", args: { company: frm.doc.company, country: frm.doc.country, rate: frm.doc.vat_rate }, freeze: true })
          .then((r) => { frappe.show_alert({ message: __("{0} template(s) created", [(r.message.created || []).length]), indicator: "green" }); frm.reload_doc(); })
      )
    ).addClass("btn-primary");
  },
  company(frm) {
    if (!frm.doc.company || frm.doc.country) return;
    frappe.db.get_value("Company", frm.doc.company, "country").then((r) => { if (r.message && r.message.country) frm.set_value("country", r.message.country); });
  },
});
