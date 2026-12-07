function nxg_d_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.delivery.${method}`, args: Object.assign({ note: frm.doc.name }, args || {}), freeze: true }).then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Dispatch Note", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    const notes = {
      Draft: [__("Check the load, add vehicle and driver, then dispatch. Only Ready openings with a passed final inspection can go."), "orange"],
      Dispatched: [__("On its way. Mark it delivered when the customer has received it."), "blue"],
      Delivered: [__("Delivered."), "green"],
      Cancelled: [__("Cancelled."), "red"],
    };
    if (notes[s]) frm.set_intro(notes[s][0], notes[s][1]);
    if (!frm.is_dirty()) {
      if (s === "Draft") frm.add_custom_button(__("Dispatch"), () => frappe.confirm(__("Dispatch this load? A draft Delivery Note is created."), () => nxg_d_call(frm, "dispatch"))).addClass("btn-primary");
      if (s === "Dispatched") frm.add_custom_button(__("Mark Delivered"), () => frappe.prompt({ fieldname: "received_by", label: __("Received By"), fieldtype: "Data", reqd: 1 }, (v) => nxg_d_call(frm, "deliver", v), __("Delivery received"))).addClass("btn-primary");
      if (["Draft", "Dispatched"].includes(s)) frm.add_custom_button(__("Cancel Note"), () => frappe.confirm(__("Cancel this dispatch note?"), () => nxg_d_call(frm, "cancel_dispatch")), __("Actions"));
    }
    frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
    if (frm.doc.delivery_note) frm.add_custom_button(__("Delivery Note"), () => frappe.set_route("Form", "Delivery Note", frm.doc.delivery_note), __("View"));
  },
});
