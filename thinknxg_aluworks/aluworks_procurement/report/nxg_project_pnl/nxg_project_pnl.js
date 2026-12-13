frappe.query_reports["NXG Project PnL"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company"), reqd: 1 },
    { fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.year_start() },
    { fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today() },
    { fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Project\nProject Revision\nBudget Head\nCost Center\nBranch\nAccount", default: "Project" },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "project_revision", label: __("Project Revision"), fieldtype: "Link", options: "NXG Project Revision" },
    { fieldname: "budget_head", label: __("Budget Head"), fieldtype: "Link", options: "NXG Budget Head" },
    { fieldname: "cost_center", label: __("Cost Center"), fieldtype: "Link", options: "Cost Center" },
    { fieldname: "account", label: __("Account"), fieldtype: "Link", options: "Account" },
    { fieldname: "only_projects", label: __("Project Entries Only"), fieldtype: "Check", default: 1 },
  ],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (data && data.group === __("Total")) return `<b>${value}</b>`;
    if (column.fieldname === "profit" && data) return `<span style="color:var(--${data.profit < 0 ? "red" : "green"}-600)">${value}</span>`;
    return value;
  },
};
