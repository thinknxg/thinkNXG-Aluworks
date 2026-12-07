function nxg_e_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.tax.${method}`, args: Object.assign({ record: frm.doc.name }, args || {}), freeze: true }).then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG EInvoice Record", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    if (s === "Ready") frm.set_intro(__("Every required field is present. Hand it to your e-invoicing app."), "green");
    else if (s === "Not Ready") frm.set_intro(__("Fix what is missing on the Sales Invoice or the Tax Profile, then check again."), "orange");
    else if (s === "Handed Over") frm.set_intro(__("Handed over. Reference: {0}", [frm.doc.external_reference || ""]), "blue");
    if (frm.is_dirty() || s === "Handed Over") { frm.add_custom_button(__("Sales Invoice"), () => frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice), __("View")); return; }
    frm.add_custom_button(__("Check Again"), () => nxg_e_call(frm, "recheck_einvoice"));
    if (s === "Ready") {
      frm.add_custom_button(__("Hand Over"), () => frappe.call({ method: "thinknxg_aluworks.api.tax.einvoice_handlers" }).then((r) => {
        const hs = r.message || [];
        if (!hs.length) { frappe.msgprint(__("No e-invoicing app has registered a handler. Send the data yourself, then use Mark as Handed Over.")); return; }
        const send = (h) => nxg_e_call(frm, "hand_over_einvoice", { handler: h });
        if (hs.length === 1) return send(hs[0]);
        frappe.prompt({ fieldname: "handler", label: __("Handler"), fieldtype: "Select", options: hs.join("\n"), reqd: 1 }, (v) => send(v.handler), __("Choose the e-invoicing app"));
      })).addClass("btn-primary");
      frm.add_custom_button(__("Mark as Handed Over"), () => frappe.prompt({ fieldname: "reference", label: __("Reference From Your App"), fieldtype: "Data", reqd: 1 }, (v) => nxg_e_call(frm, "mark_einvoice_handed_over", v), __("Record the hand-over")), __("Actions"));
    }
    frm.add_custom_button(__("Sales Invoice"), () => frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice), __("View"));
  },
});
