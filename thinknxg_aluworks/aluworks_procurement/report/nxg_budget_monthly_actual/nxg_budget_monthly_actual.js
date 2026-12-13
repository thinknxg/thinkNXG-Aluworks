frappe.query_reports["NXG Budget Monthly Actual"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "status", label: __("Budget Status"), fieldtype: "Select", options: "Approved\nClosed", default: "Approved" },
    { fieldname: "from_month", label: __("From Month (YYYY-MM)"), fieldtype: "Data" },
    { fieldname: "to_month", label: __("To Month (YYYY-MM)"), fieldtype: "Data" },
  ],
};
