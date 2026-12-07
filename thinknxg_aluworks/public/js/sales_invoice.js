frappe.ui.form.on("Sales Invoice", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.docstatus === 2 || !frappe.model.can_create("NXG EInvoice Record")) return;
    frm.add_custom_button(__("E-Invoice"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.tax.prepare_einvoice", args: { sales_invoice: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG EInvoice Record", r.message)), __("Aluworks"));
  },
});
