frappe.ui.form.on("NXG QC Inspection", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    if (frm.doc.status === "Open") {
      frm.set_intro(__("Fill in each check, then complete the inspection. Measurements are judged against their tolerance."), "blue");
      if (!frm.is_dirty()) {
        frm.add_custom_button(__("Complete Inspection"), () =>
          frappe.call({ method: "thinknxg_aluworks.api.quality.complete_inspection", args: { inspection: frm.doc.name }, freeze: true }).then(() => frm.reload_doc())
        ).addClass("btn-primary");
      }
    } else if (frm.doc.status === "Passed") frm.set_intro(__("Passed."), "green");
    else frm.set_intro(__("Failed. Rework the opening, then make a new inspection from the production order."), "red");
    frm.add_custom_button(__("Production Order"), () => frappe.set_route("Form", "NXG Production Order", frm.doc.production_order), __("View"));
  },
});
