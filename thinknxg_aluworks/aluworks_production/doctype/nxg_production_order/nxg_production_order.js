function nxg_p_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.production.${method}`, args: Object.assign({ order: frm.doc.name }, args || {}), freeze: true })
    .then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Production Order", {
  setup(frm) {
    frm.set_query("issue_warehouse", () => ({ filters: { company: frm.doc.company || undefined, is_group: 0 } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    const notes = {
      Draft: [__("Plan the cutting to see the bars, offcuts and glass sheets this order needs."), "orange"],
      Planned: [__("The cutting plan is ready. Check it, then release the order to the workshop."), "blue"],
      Released: [__("Released to the workshop. Move each opening through its stages."), "green"],
      "In Progress": [__("Work is in progress."), "green"],
      Completed: [__("Every opening is ready."), "green"],
      Cancelled: [__("This order is cancelled."), "red"],
    };
    if (notes[s]) frm.set_intro(notes[s][0], notes[s][1]);
    if (!frm.is_dirty()) {
      if (["Draft", "Planned"].includes(s)) {
        frm.add_custom_button(s === "Draft" ? __("Plan Cutting") : __("Plan Cutting Again"), () => nxg_p_call(frm, "plan_cutting")).addClass(s === "Draft" ? "btn-primary" : "");
      }
      if (s === "Planned") {
        frm.add_custom_button(__("Release to Workshop"), () => frappe.confirm(__("Release this order? The offcuts the plan uses are taken from the register."), () => nxg_p_call(frm, "release_cutting"))).addClass("btn-primary");
      }
      if (["Released", "In Progress"].includes(s)) {
        frm.add_custom_button(__("Move Opening"), () => {
          const d = new frappe.ui.Dialog({
            title: __("Move an opening"),
            fields: [
              { fieldname: "opening", label: __("Opening"), fieldtype: "Select", reqd: 1, options: (frm.doc.openings || []).map((r) => r.opening_ref).join("\n") },
              { fieldname: "stage", label: __("Stage"), fieldtype: "Select", reqd: 1, options: "Pending\nCutting\nFabrication\nGlazing\nReady" },
            ],
            primary_action_label: __("Move"),
            primary_action(v) { d.hide(); nxg_p_call(frm, "set_stage", { opening: v.opening, stage: v.stage }); },
          });
          d.show();
        }).addClass("btn-primary");
        frm.add_custom_button(__("Issue Stock"), () => nxg_p_call(frm, "issue_materials").then((r) => {
          if (r.message) frappe.set_route("Form", "Stock Entry", r.message.stock_entry);
        }), __("Actions"));
      }
      if (s === "Released") frm.add_custom_button(__("Reopen Cutting Plan"), () => frappe.confirm(__("Return the plan to draft and put its offcuts back?"), () => nxg_p_call(frm, "reopen_cutting")), __("Actions"));
      if (!["Completed", "Cancelled"].includes(s)) frm.add_custom_button(__("Cancel Order"), () => frappe.confirm(__("Cancel this production order?"), () => nxg_p_call(frm, "cancel_order")), __("Actions"));
    }
    frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
    if (frm.doc.cutting_plan) frm.add_custom_button(__("Cutting Plan"), () => frappe.set_route("Form", "NXG Cutting Plan", frm.doc.cutting_plan), __("View"));
    if (frm.doc.requirement) frm.add_custom_button(__("Material Requirement"), () => frappe.set_route("Form", "NXG Material Requirement", frm.doc.requirement), __("View"));
    if (frm.doc.stock_entry) frm.add_custom_button(__("Stock Entry"), () => frappe.set_route("Form", "Stock Entry", frm.doc.stock_entry), __("View"));
  },
});

frappe.ui.form.on("NXG Production Order", {
  refresh(frm) {
    if (frm.is_new() || !["Released", "In Progress", "Completed"].includes(frm.doc.status)) return;
    if (!frappe.model.can_create("NXG QC Inspection")) return;
    frm.add_custom_button(__("Inspect Opening"), () => {
      const d = new frappe.ui.Dialog({
        title: __("Inspect an opening"),
        fields: [
          { fieldname: "opening", label: __("Opening"), fieldtype: "Select", reqd: 1, options: (frm.doc.openings || []).map((r) => r.opening_ref).join("\n") },
          { fieldname: "stage", label: __("Stage"), fieldtype: "Select", reqd: 1, options: "Fabrication\nFinal", default: "Fabrication" },
        ],
        primary_action_label: __("Start"),
        primary_action(v) {
          const row = (frm.doc.openings || []).find((r) => r.opening_ref === v.opening);
          d.hide();
          frappe.call({ method: "thinknxg_aluworks.api.quality.create_inspection", args: { production_order: frm.doc.name, project_opening: row.project_opening, stage: v.stage }, freeze: true })
            .then((r) => frappe.set_route("Form", "NXG QC Inspection", r.message));
        },
      });
      d.show();
    }, __("Actions"));
    frm.add_custom_button(__("Inspections"), () => frappe.set_route("List", "NXG QC Inspection", { production_order: frm.doc.name }), __("View"));
  },
});
