frappe.ui.form.on("Lead", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Aluworks Enquiry"), () =>
      frappe.call({
        method: "thinknxg_aluworks.api.enquiry.create_enquiry_from_lead", args: { lead: frm.doc.name }, freeze: true,
        callback: (r) => { if (r.message) { frappe.model.sync(r.message); frappe.set_route("Form", r.message.doctype, r.message.name); } },
      }), __("Create"));
  },
});
