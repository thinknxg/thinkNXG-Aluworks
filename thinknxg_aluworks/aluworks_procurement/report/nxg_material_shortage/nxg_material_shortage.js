frappe.query_reports["NXG Material Shortage"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "requirement", label: __("Requirement"), fieldtype: "Link", options: "NXG Material Requirement" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
    { fieldname: "item", label: __("Item"), fieldtype: "Link", options: "Item" },
    { fieldname: "only_short", label: __("Only Short Items"), fieldtype: "Check", default: 1 },
  ],
};
