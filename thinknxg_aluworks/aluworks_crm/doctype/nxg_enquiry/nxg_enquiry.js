frappe.ui.form.on("NXG Enquiry", {
  setup(frm) {
    frm.set_query("sales_representative", () => ({ filters: { enabled: 1, user_type: "System User" } }));
    frm.set_query("lost_reason", () => ({ filters: { disabled: 0 } }));
  },
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Site Survey"), () =>
      frappe.model.open_mapped_doc({ method: "thinknxg_aluworks.api.enquiry.make_site_survey", frm }), __("Create"));
    if (!frm.doc.customer) {
      frm.add_custom_button(__("Customer"), () =>
        frappe.call({
          method: "thinknxg_aluworks.api.enquiry.make_customer", args: { enquiry: frm.doc.name }, freeze: true,
          callback: () => frm.reload_doc(),
        }), __("Create"));
    }
    if (!["Won", "Lost"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Mark Won"), () => frm.events.set_status(frm, "Won"), __("Status"));
      frm.add_custom_button(__("Mark Lost"), () => frm.events.ask_lost(frm), __("Status"));
    } else if (frm.doc.status === "Lost") {
      frm.add_custom_button(__("Reopen"), () => frm.events.set_status(frm, "Open"), __("Status"));
    }
    frm.add_custom_button(__("Openings"), () => frappe.set_route("List", "NXG Project Opening", { enquiry: frm.doc.name }), __("View"));
    frm.add_custom_button(__("Site Surveys"), () => frappe.set_route("List", "NXG Site Survey", { enquiry: frm.doc.name }), __("View"));
  },
  set_status(frm, status) {
    frm.set_value("status", status).then(() => frm.save());
  },
  ask_lost(frm) {
    frappe.prompt(
      [
        { fieldname: "lost_reason", label: __("Lost Reason"), fieldtype: "Link", options: "Quotation Lost Reason", reqd: 1 },
        { fieldname: "lost_remarks", label: __("Remarks"), fieldtype: "Small Text" },
      ],
      (v) => frm.set_value({ status: "Lost", lost_reason: v.lost_reason, lost_remarks: v.lost_remarks }).then(() => frm.save()),
      __("Mark Enquiry Lost"), __("Mark Lost")
    );
  },
  customer(frm) {
    if (!frm.doc.customer) return;
    frappe.db.get_value("Customer", frm.doc.customer, ["customer_name", "mobile_no", "email_id"]).then(({ message }) => {
      if (!message) return;
      frm.set_value("customer_name", message.customer_name);
      if (!frm.doc.mobile_no && message.mobile_no) frm.set_value("mobile_no", message.mobile_no);
      if (!frm.doc.email_id && message.email_id) frm.set_value("email_id", message.email_id);
    });
  },
});

frappe.ui.form.on("NXG Enquiry", {
  refresh(frm) {
    if (frm.is_new() || !(frappe.user.has_role("System Manager") || frappe.user.has_role("thinkNXG Administrator"))) return;
    frm.add_custom_button(__("Delete with Linked Documents"), () =>
      frappe.confirm(
        __("Delete {0} with its openings, surveys, configurations, estimates and quotations? Submitted ones are cancelled first. If any of them cannot be deleted, nothing is changed.", [frm.doc.name]),
        () => frappe.call({ method: "thinknxg_aluworks.api.cleanup.delete_enquiry_with_linked", args: { enquiry: frm.doc.name }, freeze: true, freeze_message: __("Deleting...") })
          .then(() => { frappe.show_alert({ message: __("Deleted"), indicator: "green" }); frappe.set_route("List", "NXG Enquiry"); })
      ), __("Actions"));
  },
});

frappe.ui.form.on("NXG Enquiry Follow Up", {
  follow_ups_add(frm, cdt, cdn) {
    frappe.model.set_value(cdt, cdn, "done_by", frappe.session.user);
  },
});

frappe.ui.form.on("NXG Enquiry", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Configure All Openings"), () => {
      frappe.prompt(
        [
          { fieldname: "product_system", label: __("Product System"), fieldtype: "Link", options: "NXG Product System", reqd: 1 },
          { fieldname: "product_series", label: __("Product Series"), fieldtype: "Link", options: "NXG Product Series", reqd: 1,
            get_query: () => ({ filters: { disabled: 0 } }) },
          { fieldname: "layout_template", label: __("Layout Template"), fieldtype: "Link", options: "NXG Layout Template", reqd: 1 },
          { fieldname: "colour_finish", label: __("Finish"), fieldtype: "Link", options: "NXG Colour Finish" },
          { fieldname: "glass_specification", label: __("Glass"), fieldtype: "Link", options: "NXG Glass Specification" },
        ],
        (v) => frappe.call({
          method: "thinknxg_aluworks.api.configurator.create_configurations", args: Object.assign({ enquiry: frm.doc.name }, v), freeze: true,
        }).then((r) => {
          const m = r.message || {};
          if (m.queued) frappe.msgprint(__("{0} openings are being configured in the background.", [m.openings]));
          else frappe.msgprint(__("{0} configurations created, {1} skipped.", [(m.created || []).length, (m.skipped || []).length]) +
            ((m.skipped || []).length ? "<br>" + m.skipped.map((s) => `${s.opening}: ${frappe.utils.escape_html(s.reason)}`).join("<br>") : ""));
        }),
        __("Configure All Openings"), __("Create Drafts"));
    }, __("Create"));
  },
});

frappe.ui.form.on("NXG Enquiry", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Estimate"), () => {
      frappe.call({ method: "thinknxg_aluworks.api.estimation.default_cost_sheet", args: { company: frm.doc.company } }).then((r) => {
        const opts = { enquiry: frm.doc.name };
        if (r.message) opts.cost_sheet = r.message.name;
        else frappe.show_alert({ message: __("No submitted cost sheet is valid for {0}. Create one first.", [frm.doc.company]), indicator: "orange" });
        frappe.new_doc("NXG Estimate", opts);
      });
    }, __("Create"));
    frm.add_custom_button(__("Estimates"), () => frappe.set_route("List", "NXG Estimate", { enquiry: frm.doc.name }), __("View"));
    if (frm.doc.active_estimate) {
      frm.add_custom_button(__("Approved Estimate"), () => frappe.set_route("Form", "NXG Estimate", frm.doc.active_estimate), __("View"));
    }
  },
});

frappe.ui.form.on("NXG Enquiry", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Quotation"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.quotation.create_quotation", args: { enquiry: frm.doc.name } })
        .then((r) => frappe.new_doc("NXG Quotation", r.message)), __("Create"));
    frm.add_custom_button(__("Quotations"), () => frappe.set_route("List", "NXG Quotation", { enquiry: frm.doc.name }), __("View"));
    if (frm.doc.active_quotation) frm.add_custom_button(__("Active Quotation"), () => frappe.set_route("Form", "NXG Quotation", frm.doc.active_quotation), __("View"));
    if (frm.doc.lead) frm.add_custom_button(__("Lead"), () => frappe.set_route("Form", "Lead", frm.doc.lead), __("View"));
    if (frm.doc.prospect) frm.add_custom_button(__("Prospect"), () => frappe.set_route("Form", "Prospect", frm.doc.prospect), __("View"));
  },
});
