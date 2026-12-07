/* Parity check: the editor's ghost line must use the same arithmetic as utils/editor.py.
   Run: node tests/js/test_editor_model.js   (no dependencies) */
const fs = require("fs");
const path = require("path");
const Editor = require("../../public/js/nxg_drawing_editor.js");
const cases = JSON.parse(fs.readFileSync(path.join(__dirname, "move_divider_cases.json"), "utf8"));

let failed = 0;
cases.forEach(([sizes, k, delta, expected]) => {
  const out = Editor.moveDivider(sizes, k, delta, 5, 100);
  const ok = expected === null
    ? out === null
    : out !== null && out.length === expected.length && out.every((v, i) => Math.abs(v - expected[i]) < 0.0015);
  if (!ok) {
    failed += 1;
    console.error("FAIL", JSON.stringify({ sizes, k, delta, expected, out }));
  }
});
[[2.5, 5], [-2.5, 0], [7.4, 5], [7.5, 10]].forEach(([v, want]) => {
  if (Editor.snap(v, 5) !== want) {
    failed += 1;
    console.error("FAIL snap", v, Editor.snap(v, 5), want);
  }
});
console.log(failed ? `${failed} failure(s)` : `ok: ${cases.length} move cases and 4 snap cases`);
process.exit(failed ? 1 : 0);
