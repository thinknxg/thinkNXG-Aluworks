frappe.provide("thinknxg_aluworks");

// Client-side mirror of thinknxg_aluworks.utils.units (UX only; the server is authoritative).
thinknxg_aluworks.MM_PER_UNIT = { mm: 1, cm: 10, m: 1000, in: 25.4, ft: 304.8 };

thinknxg_aluworks.convert_length = function (value, from_unit, to_unit) {
  const f = thinknxg_aluworks.MM_PER_UNIT[from_unit];
  const t = thinknxg_aluworks.MM_PER_UNIT[to_unit];
  if (!f || !t || !isFinite(Number(value))) return null;
  return Math.round(((Number(value) * f) / t) * 1000) / 1000;
};
