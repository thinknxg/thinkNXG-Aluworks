frappe.query_reports["NXG Open Snags"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
    { fieldname: "severity", label: __("Severity"), fieldtype: "Select", options: "\nMinor\nMajor\nCritical" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nOpen\nFixed\nClosed" },
    { fieldname: "only_open", label: __("Hide Closed"), fieldtype: "Check", default: 1 },
  ],
};
