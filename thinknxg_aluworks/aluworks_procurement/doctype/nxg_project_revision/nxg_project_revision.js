frappe.ui.form.on("NXG Project Revision", {
  before_workflow_action(frm) {
    return nxg_wf_reason(frm, { Reject: { field: "rejection_reason", label: "Why is the revision rejected?" } });
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    if (frm.doc.is_current) frm.set_intro(__("This is the current approved revision of {0}.", [frm.doc.project]), "green");
    else if (!["Draft", "Rejected"].includes(s)) frm.set_intro(__("This revision is {0}.", [s.toLowerCase()]), "blue");
    if (frm.is_dirty()) return;
    frm.add_custom_button(__("Project"), () => frappe.set_route("Form", "Project", frm.doc.project), __("View"));
    if (frm.doc.previous_revision) frm.add_custom_button(__("Previous Revision"), () => frappe.set_route("Form", "NXG Project Revision", frm.doc.previous_revision), __("View"));
  },
});
