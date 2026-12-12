function nxg_r_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.procurement.${method}`, args: Object.assign({ requirement: frm.doc.name }, args || {}), freeze: true })
    .then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Material Requirement", {
  setup(frm) {
    frm.set_query("warehouse", () => ({ filters: { company: frm.doc.company || undefined, is_group: 0 } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const open = ["Draft", "Planned"].includes(frm.doc.status);
    if (!open) frm.set_intro(__("This requirement is {0}.", [frm.doc.status.toLowerCase()]), "blue");
    else if (frm.doc.status === "Draft") frm.set_intro(__("Not planned yet. Plan it to reserve free stock and see the shortage."), "orange");
    else if (frm.doc.fully_covered) frm.set_intro(__("All materials are covered by reserved stock."), "green");
    else frm.set_intro(__("{0} item(s) are short. Request the shortage from purchasing.", [frm.doc.short_items]), "orange");
    if (open && !frm.is_dirty()) {
      frm.add_custom_button(frm.doc.status === "Draft" ? __("Plan Materials") : __("Refresh Stock"), () => nxg_r_call(frm, "plan_requirement")).addClass(frm.doc.status === "Draft" ? "btn-primary" : "");
      if (frm.doc.status === "Planned" && !frm.doc.fully_covered) {
        frm.add_custom_button(__("Request Shortage"), () => nxg_r_call(frm, "request_materials").then((r) => {
          if (!(r.message || {}).material_request) frappe.show_alert({ message: __("Nothing left to request."), indicator: "blue" });
        })).addClass("btn-primary");
      }
      frm.add_custom_button(__("Close"), () => frappe.confirm(__("Release the reservations and close this requirement?"), () => nxg_r_call(frm, "close_requirement")), __("Actions"));
      frm.add_custom_button(__("Cancel Requirement"), () => frappe.confirm(__("Release the reservations and cancel this requirement?"), () => nxg_r_call(frm, "close_requirement", { cancel: 1 })), __("Actions"));
    }
    frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
    frm.add_custom_button(__("Quotation"), () => frappe.set_route("Form", "NXG Quotation", frm.doc.nxg_quotation), __("View"));
    frm.add_custom_button(__("Material Requests"), () => frappe.set_route("List", "Material Request", { nxg_requirement: frm.doc.name }), __("View"));
    frm.add_custom_button(__("Reservations"), () => frappe.set_route("List", "NXG Stock Reservation", { requirement: frm.doc.name }), __("View"));
  },
});

frappe.ui.form.on("NXG Material Requirement", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Planned" || !frappe.model.can_create("NXG Project BOQ")) return;
    frm.add_custom_button(__("Create BOQ"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.boq.create_boq_from_requirement", args: { requirement: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG Project BOQ", r.message)), __("Actions"));
  },
});
