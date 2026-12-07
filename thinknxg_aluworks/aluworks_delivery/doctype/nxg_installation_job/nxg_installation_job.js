function nxg_i_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.delivery.${method}`, args: Object.assign({ job: frm.doc.name }, args || {}), freeze: true }).then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Installation Job", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    const notes = {
      Scheduled: [__("Scheduled. Move each opening as the crew starts and finishes it."), "blue"],
      "In Progress": [__("Fitting in progress."), "blue"],
      Snagging: [__("Every opening is installed. Close the open snags."), "orange"],
      "Handover Pending": [__("All installed and no open snags. Ready for the customer handover."), "green"],
      Completed: [__("Handed over."), "green"],
      Cancelled: [__("Cancelled."), "red"],
    };
    if (notes[s]) frm.set_intro(notes[s][0], notes[s][1]);
    const live = !["Completed", "Cancelled"].includes(s);
    if (live && !frm.is_dirty()) {
      frm.add_custom_button(__("Move Opening"), () => {
        const d = new frappe.ui.Dialog({
          title: __("Installation status"),
          fields: [
            { fieldname: "opening", label: __("Opening"), fieldtype: "Select", reqd: 1, options: (frm.doc.openings || []).map((r) => r.opening_ref).join("\n") },
            { fieldname: "status", label: __("Status"), fieldtype: "Select", reqd: 1, options: "Pending\nIn Progress\nInstalled" },
          ],
          primary_action_label: __("Set"),
          primary_action(v) { d.hide(); nxg_i_call(frm, "set_install_status", v); },
        });
        d.show();
      }).addClass("btn-primary");
      frm.add_custom_button(__("Add Snag"), () => {
        const d = new frappe.ui.Dialog({
          title: __("Add a snag"),
          fields: [
            { fieldname: "opening", label: __("Opening"), fieldtype: "Select", options: "\n" + (frm.doc.openings || []).map((r) => r.opening_ref).join("\n") },
            { fieldname: "severity", label: __("Severity"), fieldtype: "Select", options: "Minor\nMajor\nCritical", default: "Minor" },
            { fieldname: "description", label: __("Defect"), fieldtype: "Small Text", reqd: 1 },
          ],
          primary_action_label: __("Add"),
          primary_action(v) {
            const row = (frm.doc.openings || []).find((r) => r.opening_ref === v.opening);
            d.hide();
            nxg_i_call(frm, "add_snag", { description: v.description, severity: v.severity, opening: row ? row.project_opening : null });
          },
        });
        d.show();
      }, __("Actions"));
      if (s === "Handover Pending") {
        frm.add_custom_button(__("Hand Over"), () => frappe.prompt([
          { fieldname: "signatory", label: __("Accepted By"), fieldtype: "Data", reqd: 1 },
          { fieldname: "notes", label: __("Notes"), fieldtype: "Small Text" },
        ], (v) => nxg_i_call(frm, "hand_over", v), __("Customer handover"))).addClass("btn-primary");
      }
      frm.add_custom_button(__("Cancel Job"), () => frappe.confirm(__("Cancel this installation job?"), () => nxg_i_call(frm, "cancel_job")), __("Actions"));
    }
    frm.add_custom_button(__("Snags"), () => frappe.set_route("List", "NXG Snag", { installation_job: frm.doc.name }), __("View"));
    frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
  },
});

frappe.ui.form.on("NXG Installation Job", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Completed" || !frappe.model.can_create("NXG Warranty")) return;
    frm.add_custom_button(__("Issue Warranties"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.aftersales.issue_warranties", args: { job: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("List", "NXG Warranty", { installation_job: frm.doc.name })), __("Actions"));
    frm.add_custom_button(__("Warranties"), () => frappe.set_route("List", "NXG Warranty", { installation_job: frm.doc.name }), __("View"));
  },
});
