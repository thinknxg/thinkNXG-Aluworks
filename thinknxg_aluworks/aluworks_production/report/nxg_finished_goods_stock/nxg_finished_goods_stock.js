frappe.query_reports["NXG Finished Goods Stock"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "sales_order", label: __("Sales Order"), fieldtype: "Link", options: "Sales Order" },
    { fieldname: "production_order", label: __("Production Order"), fieldtype: "Link", options: "NXG Production Order" },
  ],
};
