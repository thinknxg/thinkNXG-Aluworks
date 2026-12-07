frappe.query_reports["NXG Go-Live Check"] = {
  filters: [],
  formatter(value, row, column, data, default_formatter) {
    value = default_formatter(value, row, column, data);
    if (column.fieldname === "level" && data) {
      const c = { Pass: "green", Warn: "orange", Fail: "red" }[data.level];
      value = `<span class="indicator-pill ${c}">${data.level}</span>`;
    }
    return value;
  },
};
