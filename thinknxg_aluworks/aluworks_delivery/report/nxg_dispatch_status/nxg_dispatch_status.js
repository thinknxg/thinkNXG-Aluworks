frappe.query_reports["NXG Dispatch Status"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
    { fieldname: "only_open", label: __("Only Openings Still to Send"), fieldtype: "Check", default: 1 },
  ],
};
