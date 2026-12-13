frappe.query_reports["NXG BOQ Revision Analysis"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "boq", label: __("BOQ"), fieldtype: "Link", options: "NXG Project BOQ" },
    { fieldname: "project_revision", label: __("Project Revision"), fieldtype: "Link", options: "NXG Project Revision" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nPending Approval\nApplied\nRejected\nCancelled" },
  ],
};
