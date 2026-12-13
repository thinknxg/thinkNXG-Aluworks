frappe.query_reports["NXG Material Requirement Variation"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "boq", label: __("BOQ"), fieldtype: "Link", options: "NXG Project BOQ" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nAdditional to Request\nOver Requested\nOver Ordered\nSurplus Received\nCovered\nRemoved" },
    { fieldname: "only_exceptions", label: __("Only Rows Needing Attention"), fieldtype: "Check" },
  ],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (column.fieldname === "status" && data) {
      const colour = { "Surplus Received": "red", "Over Ordered": "red", "Over Requested": "orange", "Additional to Request": "blue", Covered: "green", Removed: "gray" }[data.status] || "gray";
      return `<span class="indicator-pill ${colour}">${data.status}</span>`;
    }
    if (column.fieldname === "revision_change" && data && data.revision_change) {
      return `<span style="color:var(--${data.revision_change < 0 ? "red" : "green"}-600)">${value}</span>`;
    }
    return value;
  },
};
