function nxg_b_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.boq.${method}`, args: Object.assign({ boq: frm.doc.name }, args || {}), freeze: true })
    .then((r) => { frm.reload_doc(); return r; });
}

function nxg_b_fetch(frm) {
  frappe.call({ method: "thinknxg_aluworks.api.boq.requirement_candidates", args: { boq: frm.doc.name }, freeze: true }).then((r) => {
    const list = r.message || [];
    if (!list.length) return frappe.msgprint(__("This Sales Order has no planned Material Requirement. Plan one first."));
    const d = new frappe.ui.Dialog({
      title: __("Get Materials from Material Requirements"),
      fields: [{ fieldtype: "HTML", fieldname: "info" }].concat(list.map((c) => ({
        fieldtype: "Check", fieldname: c.name, label: `${c.name} - ${__("{0} item(s) to buy", [c.items])}${c.imported_in ? " - " + __("already in {0}", [c.imported_in]) : ""}`,
        default: c.items && !c.imported_in ? 1 : 0, read_only: c.imported_in ? 1 : 0,
      }))),
      primary_action_label: __("Get Materials"),
      primary_action(values) {
        const picked = list.filter((c) => values[c.name] && !c.imported_in).map((c) => c.name);
        if (!picked.length) return frappe.msgprint(__("Choose a requirement."));
        d.hide();
        nxg_b_call(frm, "fetch_requirements", { requirements: JSON.stringify(picked) }).then((res) => {
          const m = res.message || {};
          frappe.show_alert({ message: __("{0} item(s) added, {1} skipped (nothing left to request).", [m.added || 0, m.skipped || 0]), indicator: "green" });
        });
      },
    });
    d.fields_dict.info.$wrapper.html(`<p class="text-muted">${__("Only the shortage not yet requested is fetched. Items already on the BOQ keep their additional quantity and rate.")}</p>`);
    d.show();
  });
}

function nxg_b_refresh(frm) {
  frappe.call({ method: "thinknxg_aluworks.api.boq.refresh_preview", args: { boq: frm.doc.name }, freeze: true }).then((r) => {
    const diffs = r.message || [];
    if (!diffs.length) return frappe.show_alert({ message: __("The BOQ matches its Material Requirements."), indicator: "green" });
    const rows = diffs.map((x, i) => `<tr><td><input type="checkbox" class="nxg-b-pick" data-i="${i}" checked></td><td>${frappe.utils.escape_html(x.requirement)}</td><td>${frappe.utils.escape_html(x.item_code || "")}</td><td>${__(x.status)}</td><td class="text-right">${x.old}</td><td class="text-right">${x.new}</td></tr>`).join("");
    const d = new frappe.ui.Dialog({
      title: __("Review Shortage Changes"),
      fields: [{ fieldtype: "HTML", fieldname: "tbl" }],
      primary_action_label: __("Apply Selected"),
      primary_action() {
        const keys = [];
        d.$wrapper.find(".nxg-b-pick:checked").each(function () { keys.push(diffs[$(this).data("i")]); });
        d.hide();
        if (keys.length) nxg_b_call(frm, "apply_refresh", { keys: JSON.stringify(keys) });
      },
    });
    d.fields_dict.tbl.$wrapper.html(`<table class="table table-bordered"><thead><tr><th></th><th>${__("Requirement")}</th><th>${__("Item")}</th><th>${__("Change")}</th><th>${__("Fetched")}</th><th>${__("Now")}</th></tr></thead><tbody>${rows}</tbody></table><p class="text-muted">${__("Manual rows and additional quantities are never changed.")}</p>`);
    d.show();
  });
}

frappe.ui.form.on("NXG Project BOQ", {
  setup(frm) {
    frm.set_query("sales_order", () => ({ filters: { docstatus: ["!=", 2] } }));
    frm.set_query("warehouse", "items", () => ({ filters: { company: frm.doc.company || undefined, is_group: 0 } }));
  },
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const editable = ["Draft", "Pending Review"].includes(frm.doc.status);
    if (frm.doc.unpriced_items) frm.set_intro(__("{0} item(s) have no rate yet. Enter a rate or add an Item Price before approval.", [frm.doc.unpriced_items]), "orange");
    if (!editable) frm.set_intro(__("This BOQ is {0}.", [frm.doc.status.toLowerCase()]), "blue");
    if (editable && !frm.is_dirty()) {
      frm.add_custom_button(__("Get Materials"), () => nxg_b_fetch(frm), __("Actions")).addClass("btn-primary");
      if ((frm.doc.sources || []).length) frm.add_custom_button(__("Refresh Shortage"), () => nxg_b_refresh(frm), __("Actions"));
    }
    frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
    if (frm.doc.project) frm.add_custom_button(__("Project"), () => frappe.set_route("Form", "Project", frm.doc.project), __("View"));
    frm.add_custom_button(__("Material Requests"), () => frappe.set_route("List", "Material Request", { nxg_boq: frm.doc.name }), __("View"));
  },
});

frappe.ui.form.on("NXG BOQ Item", {
  item_code(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    if (!row.item_code) return;
    frappe.db.get_value("Item", row.item_code, ["item_name", "stock_uom", "description"]).then((r) => {
      const v = r.message || {};
      frappe.model.set_value(cdt, cdn, { item_name: v.item_name, uom: row.uom || v.stock_uom, description: row.description || (v.description || "").slice(0, 500) });
    });
  },
});

function nxg_b_act(frm, action, reason) {
  return frappe.call({ method: "thinknxg_aluworks.api.boq.act", args: { boq: frm.doc.name, action, reason }, freeze: true }).then(() => frm.reload_doc());
}
function nxg_b_ask(frm, action, title) {
  frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => nxg_b_act(frm, action, v.reason), title, __("Continue"));
}

frappe.ui.form.on("NXG Project BOQ", {
  refresh(frm) {
    if (frm.is_new() || frm.is_dirty()) return;
    const s = frm.doc.status;
    const step = (label, action, primary) => { const b = frm.add_custom_button(label, () => nxg_b_act(frm, action)); if (primary) b.addClass("btn-primary"); return b; };
    if (s === "Draft") step(__("Send for Review"), "submit_review", true);
    if (s === "Pending Review") { step(__("Send for Approval"), "send_approval", true); frm.add_custom_button(__("Reject"), () => nxg_b_ask(frm, "reject", __("Reject BOQ")), __("Actions")); }
    if (s === "Pending Approval") { step(__("Approve"), "approve", true); frm.add_custom_button(__("Reject"), () => nxg_b_ask(frm, "reject", __("Reject BOQ")), __("Actions")); }
    if (s === "Rejected") step(__("Reopen"), "reopen", true);
    if (s === "Approved") frm.add_custom_button(__("Revise"), () => nxg_b_ask(frm, "revise", __("Revise BOQ")), __("Actions"));
    if (["Draft", "Pending Review", "Pending Approval", "Approved", "Rejected"].includes(s)) {
      frm.add_custom_button(__("Cancel BOQ"), () => frappe.confirm(__("Cancel this BOQ? Its requirements become available to another BOQ."), () => nxg_b_act(frm, "cancel_boq")), __("Actions"));
    }
    if (["Approved", "Material Request Created", "Partially Procured"].includes(s)) {
      frm.add_custom_button(__("Create Material Request"), () => frappe.call({ method: "thinknxg_aluworks.api.boq.create_material_request", args: { boq: frm.doc.name }, freeze: true }).then((r) => {
        const name = (r.message || {}).material_request;
        if (name) frappe.set_route("Form", "Material Request", name);
        else frappe.show_alert({ message: __("Everything on this BOQ is already requested."), indicator: "blue" });
      })).addClass("btn-primary");
    }
  },
});

frappe.ui.form.on("NXG Project BOQ", {
  refresh(frm) {
    if (frm.is_new() || !["Approved", "Material Request Created", "Partially Procured", "Completed"].includes(frm.doc.status)) return;
    if (!frappe.model.can_create("NXG Project Budget")) return;
    frm.add_custom_button(__("Create Budget"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.budget.create_budget_from_boq", args: { boq: frm.doc.name }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG Project Budget", r.message)), __("Actions"));
  },
});

frappe.ui.form.on("NXG Project BOQ", {
  refresh(frm) {
    if (frm.is_new() || !["Approved", "Material Request Created", "Partially Procured", "Completed"].includes(frm.doc.status)) return;
    frm.add_custom_button(__("Revision Request"), () => frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason for the change"), reqd: 1 }, (v) =>
      frappe.call({ method: "thinknxg_aluworks.api.boq_revision.create", args: { boq: frm.doc.name, reason: v.reason }, freeze: true }).then((r) => frappe.set_route("Form", "NXG BOQ Revision Request", r.message)),
      __("Revise BOQ"), __("Create")), __("Actions"));
    frappe.db.get_list("NXG BOQ Revision Request", { filters: { boq: frm.doc.name }, fields: ["name", "status"], limit: 20 }).then((rows) => {
      rows.forEach((r) => frm.add_custom_button(r.name + " (" + r.status + ")", () => frappe.set_route("Form", "NXG BOQ Revision Request", r.name), __("Revisions")));
    });
  },
});

function nxg_show_reconciliation(rows, title) {
  const css = { "Surplus Received": "red", "Over Ordered": "red", "Over Requested": "orange", "Additional to Request": "blue", Covered: "green", Removed: "gray" };
  const body = rows.map((r) => `<tr><td>${frappe.utils.escape_html(r.item_code)}</td><td class="text-right">${flt(r.boq_qty)}</td><td class="text-right">${flt(r.requested)}</td><td class="text-right">${flt(r.ordered)}</td><td class="text-right">${flt(r.received)}</td><td class="text-right">${flt(r.consumed)}</td><td class="text-right">${flt(r.to_request)}</td><td class="text-right">${flt(r.over_requested) + flt(r.over_ordered) + flt(r.surplus_received)}</td><td><span class="indicator-pill ${css[r.status] || "gray"}">${r.status}</span></td></tr>`).join("");
  const d = new frappe.ui.Dialog({ title, size: "extra-large", fields: [{ fieldtype: "HTML", fieldname: "t" }] });
  d.fields_dict.t.$wrapper.html(`<table class="table table-bordered"><thead><tr><th>${__("Item")}</th><th>${__("Qty")}</th><th>${__("Requested")}</th><th>${__("Ordered")}</th><th>${__("Received")}</th><th>${__("Consumed")}</th><th>${__("To Request")}</th><th>${__("Excess")}</th><th>${__("Status")}</th></tr></thead><tbody>${body}</tbody></table>`);
  d.show();
}

frappe.ui.form.on("NXG Project BOQ", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status === "Draft") return;
    frm.add_custom_button(__("Reconciliation"), () => frappe.call({ method: "thinknxg_aluworks.api.boq_revision.reconcile", args: { boq: frm.doc.name }, freeze: true }).then((r) => nxg_show_reconciliation(r.message || [], __("Material reconciliation of {0}", [frm.doc.name]))), __("View"));
  },
});
