function nxg_pr_act(frm, action, reason) {
  return frappe.call({ method: "thinknxg_aluworks.api.revision.act", args: { revision: frm.doc.name, action, reason }, freeze: true }).then(() => frm.reload_doc());
}

frappe.ui.form.on("NXG Project Revision", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    if (frm.doc.is_current) frm.set_intro(__("This is the current approved revision of {0}.", [frm.doc.project]), "green");
    else if (!["Draft", "Rejected"].includes(s)) frm.set_intro(__("This revision is {0}.", [s.toLowerCase()]), "blue");
    if (frm.is_dirty()) return;
    const step = (label, action) => frm.add_custom_button(label, () => nxg_pr_act(frm, action)).addClass("btn-primary");
    if (s === "Draft") step(__("Send for Approval"), "submit_approval");
    if (s === "Pending Approval") {
      step(__("Approve"), "approve");
      frm.add_custom_button(__("Reject"), () => frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => nxg_pr_act(frm, "reject", v.reason), __("Reject Revision"), __("Reject")), __("Actions"));
    }
    if (s === "Rejected") step(__("Reopen"), "reopen");
    if (s === "Approved") frm.add_custom_button(__("Close Revision"), () => frappe.confirm(__("Close this revision? Only Journal Entries can then be posted to it."), () => nxg_pr_act(frm, "close_revision")), __("Actions"));
    if (["Draft", "Pending Approval", "Rejected", "Approved"].includes(s)) frm.add_custom_button(__("Cancel Revision"), () => frappe.confirm(__("Cancel this revision?"), () => nxg_pr_act(frm, "cancel_revision")), __("Actions"));
    frm.add_custom_button(__("Project"), () => frappe.set_route("Form", "Project", frm.doc.project), __("View"));
    if (frm.doc.previous_revision) frm.add_custom_button(__("Previous Revision"), () => frappe.set_route("Form", "NXG Project Revision", frm.doc.previous_revision), __("View"));
  },
});
