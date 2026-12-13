function nxg_br_act(frm, action, reason) {
  return frappe.call({ method: "thinknxg_aluworks.api.boq_revision.act", args: { request: frm.doc.name, action, reason }, freeze: true }).then(() => frm.reload_doc());
}
function nxg_br_filter(frm, kind) {
  const grid = frm.fields_dict.items.grid;
  grid.grid_rows.forEach((r) => r.wrapper.toggle(!kind || r.doc.change_type === kind));
}

frappe.ui.form.on("NXG BOQ Revision Request", {
  setup(frm) {
    frm.set_query("boq", () => ({ filters: { status: ["in", ["Approved", "Material Request Created", "Partially Procured", "Completed"]] } }));
    frm.set_query("project_revision", () => ({ filters: { status: "Approved", project: frm.doc.project || undefined } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    const colour = { Draft: "orange", "Pending Approval": "blue", Applied: "green", Rejected: "red", Cancelled: "gray" }[s] || "blue";
    if (!["Draft", "Rejected"].includes(s)) frm.set_intro(__("This revision is {0}.", [s.toLowerCase()]), colour);
    ["Added", "Modified", "Removed"].forEach((k) => frm.add_custom_button(__(k) + " (" + (frm.doc[k.toLowerCase() + "_count"] || 0) + ")", () => nxg_br_filter(frm, k), __("Compare")));
    frm.add_custom_button(__("All Rows"), () => nxg_br_filter(frm, null), __("Compare"));
    frm.add_custom_button(__("BOQ"), () => frappe.set_route("Form", "NXG Project BOQ", frm.doc.boq), __("View"));
    if (frm.is_dirty()) return;
    const step = (label, action) => frm.add_custom_button(label, () => nxg_br_act(frm, action)).addClass("btn-primary");
    if (s === "Draft") {
      step(__("Send for Approval"), "submit_approval");
      frm.add_custom_button(__("Reload BOQ Rows"), () => frappe.confirm(__("Discard the changes and reload every BOQ row?"), () => nxg_br_act(frm, "reload_rows")), __("Actions"));
    }
    if (s === "Pending Approval") {
      step(__("Approve and Apply"), "approve");
      frm.add_custom_button(__("Reject"), () => frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => nxg_br_act(frm, "reject", v.reason), __("Reject Revision"), __("Reject")), __("Actions"));
    }
    if (s === "Rejected") step(__("Reopen"), "reopen");
    if (["Draft", "Pending Approval", "Rejected"].includes(s)) frm.add_custom_button(__("Cancel Revision"), () => frappe.confirm(__("Cancel this revision?"), () => nxg_br_act(frm, "cancel_request")), __("Actions"));
  },
});

frappe.ui.form.on("NXG BOQ Revision Item", {
  new_qty(frm, cdt, cdn) { nxg_br_row(frm, cdt, cdn); },
  new_rate(frm, cdt, cdn) { nxg_br_row(frm, cdt, cdn); },
  remove(frm, cdt, cdn) { nxg_br_row(frm, cdt, cdn); },
});
function nxg_br_row(frm, cdt, cdn) {
  const r = locals[cdt][cdn];
  const amount = r.remove ? 0 : flt(r.new_qty) * flt(r.new_rate);
  frappe.model.set_value(cdt, cdn, "new_amount", amount);
  frappe.model.set_value(cdt, cdn, "amount_variance", amount - flt(r.old_amount));
}

function nxg_show_reconciliation(rows, title) {
  const css = { "Surplus Received": "red", "Over Ordered": "red", "Over Requested": "orange", "Additional to Request": "blue", Covered: "green", Removed: "gray" };
  const body = rows.map((r) => `<tr><td>${frappe.utils.escape_html(r.item_code)}</td><td class="text-right">${flt(r.boq_qty)}</td><td class="text-right">${flt(r.requested)}</td><td class="text-right">${flt(r.ordered)}</td><td class="text-right">${flt(r.received)}</td><td class="text-right">${flt(r.consumed)}</td><td class="text-right">${flt(r.to_request)}</td><td class="text-right">${flt(r.over_requested) + flt(r.over_ordered) + flt(r.surplus_received)}</td><td><span class="indicator-pill ${css[r.status] || "gray"}">${r.status}</span></td></tr>`).join("");
  const d = new frappe.ui.Dialog({ title, size: "extra-large", fields: [{ fieldtype: "HTML", fieldname: "t" }] });
  d.fields_dict.t.$wrapper.html(`<table class="table table-bordered"><thead><tr><th>${__("Item")}</th><th>${__("Qty")}</th><th>${__("Requested")}</th><th>${__("Ordered")}</th><th>${__("Received")}</th><th>${__("Consumed")}</th><th>${__("To Request")}</th><th>${__("Excess")}</th><th>${__("Status")}</th></tr></thead><tbody>${body}</tbody></table>`);
  d.show();
}

frappe.ui.form.on("NXG BOQ Revision Request", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Procurement Impact"), () => frappe.call({ method: "thinknxg_aluworks.api.boq_revision.reconcile", args: { request: frm.doc.name }, freeze: true }).then((r) => nxg_show_reconciliation(r.message || [], __("Procurement impact of {0}", [frm.doc.name]))), __("View"));
  },
});

frappe.ui.form.on("NXG BOQ Revision Request", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Applied" || frm.doc.budget_revision) return;
    frm.add_custom_button(__("Propose Budget Revision"), () => frappe.call({ method: "thinknxg_aluworks.api.budget_revision.create_for_boq_revision", args: { request: frm.doc.name }, freeze: true }).then((r) => frappe.set_route("Form", "NXG Budget Revision Request", r.message)), __("Actions"));
  },
});
