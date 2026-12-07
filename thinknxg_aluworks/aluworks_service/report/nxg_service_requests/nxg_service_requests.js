frappe.query_reports["NXG Service Requests"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nOpen\nScheduled\nIn Progress\nResolved\nClosed\nCancelled" },
    { fieldname: "priority", label: __("Priority"), fieldtype: "Select", options: "\nLow\nMedium\nHigh\nUrgent" },
    { fieldname: "verdict", label: __("Cover"), fieldtype: "Select", options: "\nIn Warranty\nOut of Warranty" },
    { fieldname: "only_open", label: __("Hide Closed and Cancelled"), fieldtype: "Check", default: 1 },
  ],
};
