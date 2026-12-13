frappe.query_reports["NXG Budget Variance"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Project\nCategory\nBudget Head", default: "Project" },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "status", label: __("Budget Status"), fieldtype: "Select", options: "Approved\nClosed", default: "Approved" },
    { fieldname: "category", label: __("Category"), fieldtype: "Select", options: "\nMaterials\nLabour\nSubcontract\nInstallation\nTransport\nOverheads\nOther" },
    { fieldname: "only_alerts", label: __("Only Rows Needing Attention"), fieldtype: "Check" },
  ],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (column.fieldname === "alert" && data) {
      const colour = { "Over budget": "red", "Forecast overrun": "orange", "Near limit": "yellow", "On track": "green" }[data.alert] || "gray";
      return `<span class="indicator-pill ${colour}">${data.alert}</span>`;
    }
    if ((column.fieldname === "variance" || column.fieldname === "forecast_variance" || column.fieldname === "variance_percent") && data && data[column.fieldname] < 0) {
      return `<span style="color:var(--red-600)">${value}</span>`;
    }
    return value;
  },
};
