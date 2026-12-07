frappe.ui.form.on("NXG Warranty", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const notes = { Active: [__("Covered until {0}.", [frappe.datetime.str_to_user(frm.doc.last_cover_date)]), "green"], Expired: [__("Cover has ended."), "orange"], Void: [__("Void: {0}", [frm.doc.void_reason || ""]), "red"] };
    if (notes[frm.doc.status]) frm.set_intro(notes[frm.doc.status][0], notes[frm.doc.status][1]);
    if (frm.is_dirty()) return;
    if (frappe.model.can_create("NXG Service Request") && frm.doc.status !== "Void") {
      frm.add_custom_button(__("Service Request"), () => {
        const d = new frappe.ui.Dialog({
          title: __("New service request"),
          fields: [
            { fieldname: "component", label: __("Part Affected"), fieldtype: "Select", reqd: 1, options: "\nFrame\nGlass\nHardware\nFinish\nInstallation\nOther" },
            { fieldname: "priority", label: __("Priority"), fieldtype: "Select", options: "Low\nMedium\nHigh\nUrgent", default: "Medium" },
            { fieldname: "description", label: __("Problem"), fieldtype: "Small Text", reqd: 1 },
          ],
          primary_action_label: __("Create"),
          primary_action(v) {
            d.hide();
            frappe.call({ method: "thinknxg_aluworks.api.aftersales.create_service_request", args: Object.assign({ warranty: frm.doc.name }, v), freeze: true })
              .then((r) => frappe.set_route("Form", "NXG Service Request", r.message));
          },
        });
        d.show();
      }).addClass("btn-primary");
    }
    if (frm.doc.status !== "Void") {
      frm.add_custom_button(__("Void Warranty"), () => frappe.prompt({ fieldname: "reason", label: __("Reason"), fieldtype: "Small Text", reqd: 1 }, (v) =>
        frappe.call({ method: "thinknxg_aluworks.api.aftersales.void_warranty", args: { warranty: frm.doc.name, reason: v.reason }, freeze: true }).then(() => frm.reload_doc()), __("Void this warranty")), __("Actions"));
    }
    frm.add_custom_button(__("Installation Job"), () => frappe.set_route("Form", "NXG Installation Job", frm.doc.installation_job), __("View"));
  },
});
