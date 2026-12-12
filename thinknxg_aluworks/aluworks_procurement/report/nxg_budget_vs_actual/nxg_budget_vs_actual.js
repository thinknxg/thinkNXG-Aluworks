frappe.query_reports["NXG Budget vs Actual"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "status", label: __("Budget Status"), fieldtype: "Select", options: "Approved\nClosed", default: "Approved" },
    { fieldname: "budget_head", label: __("Head"), fieldtype: "Link", options: "NXG Budget Head" },
    { fieldname: "only_alerts", label: __("Only Lines at or over the Warning Level"), fieldtype: "Check" },
  ],
};
