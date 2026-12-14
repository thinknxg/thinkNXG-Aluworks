frappe.ui.form.on("NXG Project Budget", {
  before_workflow_action(frm) {
    return nxg_wf_reason(frm, {
      Reject: { field: "rejection_reason", label: "Why is the budget rejected?" },
      Revise: { field: "revision_reason", label: "Why is the approved budget revised?" },
    });
  },
  setup(frm) {
    frm.set_query("project", () => ({ filters: frm.doc.company ? { company: frm.doc.company } : {} }));
    frm.set_query("budget_head", "lines", () => ({ filters: { disabled: 0 } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    if (!["Draft", "Pending Review"].includes(s)) frm.set_intro(__("This budget is {0}.", [s.toLowerCase()]), "blue");
    if (frm.is_dirty()) return;
    if (["Draft", "Pending Review"].includes(s) && frm.doc.boq) {
      frm.add_custom_button(__("Update from BOQ"), () => frappe.call({ method: "thinknxg_aluworks.api.budget.update_from_boq", args: { budget: frm.doc.name }, freeze: true }).then((r) => {
        const n = (r.message || []).length;
        frappe.show_alert({ message: n ? __("{0} line(s) changed from the BOQ.", [n]) : __("The budget matches the BOQ."), indicator: n ? "orange" : "green" });
        frm.reload_doc();
      }), __("Actions"));
    }
    if (frm.doc.boq) frm.add_custom_button(__("BOQ"), () => frappe.set_route("Form", "NXG Project BOQ", frm.doc.boq), __("View"));
    frm.add_custom_button(__("Project"), () => frappe.set_route("Form", "Project", frm.doc.project), __("View"));
  },
});

frappe.ui.form.on("NXG Project Budget", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Approved") return;
    const hot = (frm.doc.lines || []).filter((l) => (l.percent_used || 0) >= (frm.doc.warning_percent || 0) && (frm.doc.warning_percent || 0) > 0);
    if (hot.length) {
      const over = hot.some((l) => l.percent_used > 100);
      frm.set_intro(__("{0} line(s) have used {1}% or more of their budget.", [hot.length, frm.doc.warning_percent]), over ? "red" : "orange");
    }
    frm.add_custom_button(__("Refresh Costs"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.budget.refresh_costs", args: { budget: frm.doc.name }, freeze: true }).then(() => frm.reload_doc()), __("Actions"));
  },
});

frappe.ui.form.on("NXG Project Budget", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Approved") return;
    frm.add_custom_button(__("Revision Request"), () => frappe.prompt([
      { fieldname: "reason_category", fieldtype: "Select", label: __("Type"), options: "Client Variation\nDesign Change\nScope Addition\nScope Omission\nPrice Escalation\nReallocation\nContingency Release\nOther", reqd: 1 },
      { fieldname: "reason", fieldtype: "Small Text", label: __("Reason for the change"), reqd: 1 },
    ], (v) => frappe.call({ method: "thinknxg_aluworks.api.budget_revision.create", args: { budget: frm.doc.name, reason: v.reason, reason_category: v.reason_category }, freeze: true }).then((r) => frappe.set_route("Form", "NXG Budget Revision Request", r.message)),
      __("Revise Budget"), __("Create")), __("Actions"));
    frappe.db.get_list("NXG Budget Revision Request", { filters: { budget: frm.doc.name }, fields: ["name", "status"], limit: 20 }).then((rows) => {
      rows.forEach((r) => frm.add_custom_button(r.name + " (" + r.status + ")", () => frappe.set_route("Form", "NXG Budget Revision Request", r.name), __("Revisions")));
    });
  },
});
