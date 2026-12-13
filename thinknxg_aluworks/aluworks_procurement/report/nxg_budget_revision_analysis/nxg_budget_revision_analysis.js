frappe.query_reports["NXG Budget Revision Analysis"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "budget", label: __("Budget"), fieldtype: "Link", options: "NXG Project Budget" },
    { fieldname: "budget_head", label: __("Budget Head"), fieldtype: "Link", options: "NXG Budget Head" },
    { fieldname: "only_revised", label: __("Only Revised Lines"), fieldtype: "Check" },
  ],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (column.fieldname === "available" && data && data.available < 0) return `<span style="color:var(--red-600)">${value}</span>`;
    return value;
  },
};
