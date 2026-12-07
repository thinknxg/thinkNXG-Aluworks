frappe.ui.form.on("Sales Order", {
  refresh(frm) {
    if (frm.is_new() || !frm.doc.nxg_quotation || frm.doc.docstatus === 2) return;
    if (!frappe.model.can_create("NXG Material Requirement")) return;
    frm.add_custom_button(__("Material Requirement"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.procurement.create_requirement", args: { sales_order: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG Material Requirement", r.message)), __("Aluworks"));
  },
});

frappe.ui.form.on("Sales Order", {
  refresh(frm) {
    if (frm.is_new() || !frm.doc.nxg_quotation || frm.doc.docstatus === 2) return;
    if (!frappe.model.can_create("NXG Production Order")) return;
    frm.add_custom_button(__("Production Order"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.production.create_production_order", args: { sales_order: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG Production Order", r.message)), __("Aluworks"));
  },
});

frappe.ui.form.on("Sales Order", {
  refresh(frm) {
    if (frm.is_new() || !frm.doc.nxg_quotation || frm.doc.docstatus === 2) return;
    if (frappe.model.can_create("NXG Dispatch Note")) {
      frm.add_custom_button(__("Dispatch Note"), () =>
        frappe.call({ method: "thinknxg_aluworks.api.delivery.create_dispatch_note", args: { sales_order: frm.doc.name }, freeze: true })
          .then((r) => frappe.set_route("Form", "NXG Dispatch Note", r.message)), __("Aluworks"));
    }
    if (frappe.model.can_create("NXG Installation Job")) {
      frm.add_custom_button(__("Installation Job"), () =>
        frappe.call({ method: "thinknxg_aluworks.api.delivery.create_installation_job", args: { sales_order: frm.doc.name }, freeze: true })
          .then((r) => frappe.set_route("Form", "NXG Installation Job", r.message)), __("Aluworks"));
    }
  },
});
