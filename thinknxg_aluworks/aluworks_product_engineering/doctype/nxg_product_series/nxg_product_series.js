frappe.ui.form.on("NXG Product Series", {
  setup(frm) {
    frm.set_query("product_system", () => ({ filters: { disabled: 0 } }));
  },
});
