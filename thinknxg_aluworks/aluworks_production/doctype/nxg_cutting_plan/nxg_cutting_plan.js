frappe.ui.form.on("NXG Cutting Plan", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    if (frm.doc.status === "Released") frm.set_intro(__("Released to the workshop."), "green");
    else if (frm.doc.status === "Cancelled") frm.set_intro(__("This plan is cancelled."), "red");
    else if (frm.doc.unplaced_count) frm.set_intro(__("{0} piece(s) cannot be cut. See Problems.", [frm.doc.unplaced_count]), "red");
    else frm.set_intro(__("Draft. Release it from the production order."), "orange");
    frm.add_custom_button(__("Production Order"), () => frappe.set_route("Form", "NXG Production Order", frm.doc.production_order), __("View"));
    frm.add_custom_button(__("Offcuts Made"), () => frappe.set_route("List", "NXG Offcut", { source_plan: frm.doc.name }), __("View"));
  },
});
