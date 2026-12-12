frappe.query_reports["NXG BOQ Procurement Status"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "boq", label: __("BOQ"), fieldtype: "Link", options: "NXG Project BOQ" },
    { fieldname: "status", label: __("BOQ Status"), fieldtype: "Select", options: "\nApproved\nMaterial Request Created\nPartially Procured\nCompleted" },
    { fieldname: "item_code", label: __("Item"), fieldtype: "Link", options: "Item" },
    { fieldname: "only_open", label: __("Only Items Not Fully Received"), fieldtype: "Check", default: 1 },
  ],
};
