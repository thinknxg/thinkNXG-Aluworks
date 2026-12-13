function nxg_bv_act(frm, action, reason) {
  return frappe.call({ method: "thinknxg_aluworks.api.budget_revision.act", args: { request: frm.doc.name, action, reason }, freeze: true }).then((r) => {
    if (action === "propose_from_boq" && r.message && (r.message.held || []).length) frappe.msgprint(__("Held at spend: {0}", [r.message.held.join(", ")]));
    return frm.reload_doc();
  });
}
function nxg_bv_filter(frm, kind) {
  frm.fields_dict.lines.grid.grid_rows.forEach((r) => r.wrapper.toggle(!kind || r.doc.change_type === kind));
}

frappe.ui.form.on("NXG Budget Revision Request", {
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
    const step = (label, action) => frm.add_custom_button(label, () => nxg_bv_act(frm, action)).addClass("btn-primary");
    if (s === "Draft") {
      step(__("Send for Approval"), "submit_approval");
      frm.add_custom_button(__("Fill from BOQ Revisions"), () => nxg_bv_act(frm, "propose_from_boq"), __("Actions"));
      frm.add_custom_button(__("Reload Budget Lines"), () => frappe.confirm(__("Discard the changes and reload every budget line?"), () => nxg_bv_act(frm, "reload_lines")), __("Actions"));
    }
    if (s === "Pending Approval") {
      step(__("Approve and Apply"), "approve");
      frm.add_custom_button(__("Reject"), () => frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => nxg_bv_act(frm, "reject", v.reason), __("Reject Revision"), __("Reject")), __("Actions"));
    }
    if (s === "Rejected") step(__("Reopen"), "reopen");
    if (["Draft", "Pending Approval", "Rejected"].includes(s)) frm.add_custom_button(__("Cancel Revision"), () => frappe.confirm(__("Cancel this revision?"), () => nxg_bv_act(frm, "cancel_request")), __("Actions"));
  },
});

frappe.ui.form.on("NXG Budget Revision Line", {
  revised_amount(frm, cdt, cdn) {
    const r = locals[cdt][cdn];
    frappe.model.set_value(cdt, cdn, "change_amount", flt(r.revised_amount) - flt(r.current_amount));
  },
});
