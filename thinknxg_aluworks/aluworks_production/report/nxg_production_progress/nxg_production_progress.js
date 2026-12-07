frappe.query_reports["NXG Production Progress"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
    { fieldname: "status", label: __("Order Status"), fieldtype: "Select", options: "\nPlanned\nReleased\nIn Progress\nCompleted" },
    { fieldname: "stage", label: __("Stage"), fieldtype: "Select", options: "\nPending\nCutting\nFabrication\nGlazing\nReady" },
    { fieldname: "only_open", label: __("Hide Completed Orders"), fieldtype: "Check", default: 1 },
  ],
};
