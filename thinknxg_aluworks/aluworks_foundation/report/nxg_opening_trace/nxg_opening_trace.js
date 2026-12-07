frappe.query_reports["NXG Opening Trace"] = {
  filters: [
    { fieldname: "enquiry", label: __("Enquiry"), fieldtype: "Link", options: "NXG Enquiry" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
  ],
};
