function nxg_bv_act(frm, action) {
  return frappe.call({ method: "thinknxg_aluworks.api.budget_revision.act", args: { request: frm.doc.name, action }, freeze: true }).then((r) => {
    if (action === "propose_from_boq" && r.message && (r.message.held || []).length) frappe.msgprint(__("Held at spend: {0}", [r.message.held.join(", ")]));
    return frm.reload_doc();
  });
}
function nxg_bv_filter(frm, kind) {
  frm.fields_dict.lines.grid.grid_rows.forEach((r) => r.wrapper.toggle(!kind || r.doc.change_type === kind));
}

frappe.ui.form.on("NXG Budget Revision Request", {
  before_workflow_action(frm) {
    return nxg_wf_reason(frm, { Reject: { field: "rejection_reason", label: "Why is the revision rejected?" } });
  },
  setup(frm) {
    frm.set_query("budget", () => ({ filters: { status: "Approved" } }));
    frm.set_query("project_revision", () => ({ filters: { status: "Approved", project: frm.doc.project || undefined } }));
    frm.set_query("budget_head", "lines", () => ({ filters: { disabled: 0 } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    const colour = { Draft: "orange", "Pending Approval": "blue", Applied: "green", Rejected: "red", Cancelled: "gray" }[s] || "blue";
    if (!["Draft", "Rejected"].includes(s)) frm.set_intro(__("This revision is {0}.", [s.toLowerCase()]), colour);
    ["Added", "Increased", "Decreased"].forEach((k) => frm.add_custom_button(__(k), () => nxg_bv_filter(frm, k), __("Compare")));
    frm.add_custom_button(__("All Lines"), () => nxg_bv_filter(frm, null), __("Compare"));
    frm.add_custom_button(__("Budget"), () => frappe.set_route("Form", "NXG Project Budget", frm.doc.budget), __("View"));
    if (frm.is_dirty()) return;
    if (s === "Draft") {
      frm.add_custom_button(__("Fill from BOQ Revisions"), () => nxg_bv_act(frm, "propose_from_boq"), __("Actions"));
      frm.add_custom_button(__("Reload Budget Lines"), () => frappe.confirm(__("Discard the changes and reload every budget line?"), () => nxg_bv_act(frm, "reload_lines")), __("Actions"));
    }
  },
});

frappe.ui.form.on("NXG Budget Revision Line", {
  revised_amount(frm, cdt, cdn) {
    const r = locals[cdt][cdn];
    frappe.model.set_value(cdt, cdn, "change_amount", flt(r.revised_amount) - flt(r.current_amount));
  },
});
