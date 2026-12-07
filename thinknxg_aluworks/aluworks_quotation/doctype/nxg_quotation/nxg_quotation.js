function nxg_q_call(frm, method, args, freeze) {
  return frappe.call({ method: `thinknxg_aluworks.api.quotation.${method}`, args: Object.assign({ quotation: frm.doc.name }, args || {}), freeze: freeze !== false })
    .then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Quotation", {
  setup(frm) {
    frm.set_query("estimate", () => ({ filters: { enquiry: frm.doc.enquiry || undefined, status: "Approved" } }));
    frm.set_query("taxes_and_charges", () => ({ filters: { company: frm.doc.company || undefined, disabled: 0 } }));
  },
  enquiry(frm) {
    if (!frm.doc.enquiry) return;
    frappe.db.get_value("NXG Enquiry", frm.doc.enquiry, "active_estimate").then((r) => {
      const est = (r.message || {}).active_estimate;
      if (est) frm.set_value("estimate", est);
      else frappe.show_alert({ message: __("This enquiry has no approved estimate yet."), indicator: "orange" });
    });
  },
  refresh(frm) {
    const s = frm.doc.status;
    const locked = ["Issued", "Accepted", "Rejected", "Expired", "Superseded"].includes(s);
    frm.set_intro("");
    if (frm.is_new()) return;
    if (locked) frm.set_intro(__("This quotation is {0} and locked. Use New Version to change it.", [s.toLowerCase()]), "blue");
    else if (frm.doc.approval_required) frm.set_intro(__("Approval needed before it can be issued: {0}", [(frm.doc.approval_reason || "").replace(/\n/g, "; ")]), "orange");
    else frm.set_intro(__("Within the discount and margin limits."), "green");
    frm.toggle_enable(["items", "additional_discount_percent", "taxes_and_charges", "payment_terms_template", "tc_name", "terms", "valid_till", "quotation_date", "expected_delivery_date"], !locked);

    if (s === "Draft" && frm.doc.approval_required && !frm.is_dirty()) {
      frm.add_custom_button(__("Request Approval"), () => nxg_q_call(frm, "request_approval")).addClass("btn-primary");
    }
    if (s === "Pending Approval" && frappe.user.has_role(["Sales Manager", "thinkNXG Administrator", "System Manager"])) {
      frm.add_custom_button(__("Approve"), () => nxg_q_call(frm, "approve_quotation")).addClass("btn-primary");
    }
    if ((s === "Approved" || (s === "Draft" && !frm.doc.approval_required)) && !frm.is_dirty()) {
      frm.add_custom_button(__("Issue to Customer"), () =>
        frappe.confirm(__("Create the thinkNXG ERP Quotation and mark this version Issued? Earlier issued versions are superseded."), () => nxg_q_call(frm, "issue_quotation")))
        .addClass("btn-primary");
    }
    if (s === "Issued") {
      frm.add_custom_button(__("Customer Accepted"), () => frappe.prompt(
        [{ fieldname: "delivery_date", label: __("Delivery Date"), fieldtype: "Date", reqd: 1, default: frm.doc.expected_delivery_date }],
        (v) => nxg_q_call(frm, "accept_quotation", { delivery_date: v.delivery_date }),
        __("Create Sales Order"), __("Create")), __("Outcome"));
      frm.add_custom_button(__("Customer Rejected"), () => frappe.prompt(
        [{ fieldname: "reason", label: __("Reason"), fieldtype: "Link", options: "Quotation Lost Reason" }, { fieldname: "remarks", label: __("Remarks"), fieldtype: "Small Text" }],
        (v) => nxg_q_call(frm, "reject_quotation", v), __("Rejected"), __("Save")), __("Outcome"));
    }
    frm.add_custom_button(__("New Version"), () => frappe.call({ method: "thinknxg_aluworks.api.quotation.new_version", args: { quotation: frm.doc.name } })
      .then((r) => { frappe.model.sync(r.message); frappe.set_route("Form", "NXG Quotation", r.message.name); }), __("Actions"));
    if (frm.doc.erp_quotation) frm.add_custom_button(__("thinkNXG ERP Quotation"), () => frappe.set_route("Form", "Quotation", frm.doc.erp_quotation), __("View"));
    if (frm.doc.sales_order) frm.add_custom_button(__("Sales Order"), () => frappe.set_route("Form", "Sales Order", frm.doc.sales_order), __("View"));
    if (frm.doc.quotation_to && frm.doc.party_name) frm.add_custom_button(__(frm.doc.quotation_to), () => frappe.set_route("Form", frm.doc.quotation_to, frm.doc.party_name), __("View"));
    frm.add_custom_button(__("Estimate"), () => frappe.set_route("Form", "NXG Estimate", frm.doc.estimate), __("View"));
    frm.add_custom_button(__("Enquiry"), () => frappe.set_route("Form", "NXG Enquiry", frm.doc.enquiry), __("View"));
  },
});

frappe.ui.form.on("NXG Quotation", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Accepted" || !frm.doc.sales_order) return;
    if (!frappe.model.can_create("NXG Material Requirement")) return;
    frm.add_custom_button(__("Material Requirement"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.procurement.create_requirement", args: { sales_order: frm.doc.sales_order }, freeze: true })
        .then((r) => frappe.set_route("Form", "NXG Material Requirement", r.message)), __("Create"));
  },
});
