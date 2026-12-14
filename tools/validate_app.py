#!/usr/bin/env python3
"""Pre-packaging validation for thinkNXG Aluworks.

    python3 tools/validate_app.py [path/to/frappe-v16-checkout [path/to/erpnext-v16-checkout]]

Static checks (no bench needed) + framework-free unit tests. Exit code 1 on any failure.
The optional framework checkouts add: valid DocField types, Link targets that live in frappe/erpnext,
and the v16 test base class import.
"""

import ast
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP = "thinknxg_aluworks"
PKG = os.path.join(ROOT, APP)
FRAPPE = sys.argv[1] if len(sys.argv) > 1 else None
ERPNEXT = sys.argv[2] if len(sys.argv) > 2 else None

failures, checks = [], 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def scrub(s):
    return s.replace(" ", "_").replace("-", "_").lower()


FALLBACK_FIELDTYPES = set(
    "Autocomplete,Attach,Attach Image,Barcode,Button,Check,Code,Color,Column Break,Currency,Data,Date,Datetime,"
    "Duration,Dynamic Link,Float,Fold,Geolocation,Heading,HTML,HTML Editor,Icon,Image,Int,JSON,Link,Long Text,"
    "Markdown Editor,Password,Percent,Phone,Read Only,Rating,Section Break,Select,Signature,Small Text,Table,"
    "Table MultiSelect,Tab Break,Text,Text Editor,Time".split(",")
)
LAYOUT = {"Section Break", "Column Break", "Tab Break"}


def known_doctypes(*roots):
    names = set()
    for root in roots:
        if not root:
            continue
        for path in glob.glob(os.path.join(root, "**", "doctype", "*", "*.json"), recursive=True):
            try:
                with open(path, encoding="utf-8") as fh:
                    d = json.load(fh)
            except Exception:
                continue
            if isinstance(d, dict) and d.get("doctype") == "DocType":
                names.add(d.get("name"))
    return names


# ---------------------------------------------------------------- 1. python + json
py_files = [p for p in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True)]
for p in py_files:
    try:
        with open(p, encoding="utf-8") as fh:
            src = fh.read()
        compile(src, p, "exec")
        check(True, "")
    except SyntaxError as exc:
        check(False, f"syntax error: {p}: {exc}")
        src = ""
    check("\r" not in src, f"CRLF line endings in {p}")

json_docs = {}
for p in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
    try:
        with open(p, encoding="utf-8") as fh:
            json_docs[p] = json.load(fh)
        check(True, "")
    except Exception as exc:
        check(False, f"invalid JSON {p}: {exc}")

# ---------------------------------------------------------------- 2. roles module (framework-free)
sys.path.insert(0, ROOT)
from thinknxg_aluworks.setup import roles as roles_mod  # noqa: E402

ALLOWED_ROLES = set(roles_mod.ROLES) | {"System Manager", "Accounts Manager"}  # both standard roles that ERPNext installs

# thinkNXG ERP documents and reports the app links to must exist in the reference checkout of thinkNXG ERP / the framework
from thinknxg_aluworks.config.native_navigation import targets as _native_targets  # noqa: E402

_ref_dirs = {"DocType": set(), "Report": set()}
for _base in (ERPNEXT, FRAPPE):
    if not _base:
        continue
    for _root, _dirs, _names in os.walk(_base):
        if "node_modules" in _root or "/.git" in _root:
            continue
        _leaf = os.path.basename(_root)
        if _leaf + ".json" in _names:
            _kind = "DocType" if "/doctype/" in _root + "/" else "Report" if "/report/" in _root + "/" else None
            if _kind:
                _ref_dirs[_kind].add(_leaf)
_scrub = lambda n: n.lower().replace(" ", "_").replace("-", "_")  # noqa: E731
NATIVE_DOCTYPES = {t for _m, _g, (_l, k, t) in _native_targets() if k == "DocType"}
NATIVE_REPORTS = {t for _m, _g, (_l, k, t) in _native_targets() if k == "Report"}
for _kind, _names in (("DocType", NATIVE_DOCTYPES), ("Report", NATIVE_REPORTS)):
    for _n in sorted(_names):
        if _ref_dirs[_kind]:
            check(_scrub(_n) in _ref_dirs[_kind], f"native navigation: {_kind} {_n} not found in thinkNXG ERP / framework")

# ---------------------------------------------------------------- 3. doctypes
fieldtypes = set(FALLBACK_FIELDTYPES)
if FRAPPE:
    df = os.path.join(FRAPPE, "frappe", "core", "doctype", "docfield", "docfield.json")
    if os.path.exists(df):
        with open(df, encoding="utf-8") as fh:
            for f in json.load(fh)["fields"]:
                if f["fieldname"] == "fieldtype":
                    fieldtypes = {o for o in f["options"].split("\n") if o}

own = {}
for p, d in json_docs.items():
    if isinstance(d, dict) and d.get("doctype") == "DocType":
        own[d["name"]] = (p, d)
external = known_doctypes(FRAPPE, ERPNEXT) if (FRAPPE or ERPNEXT) else set()
BASELINE_EXTERNAL = {"Company", "Supplier", "Item", "UOM", "Item Group", "User", "Role"}

modules_txt = [l.strip() for l in open(os.path.join(PKG, "modules.txt"), encoding="utf-8") if l.strip()]
check(len(modules_txt) == len(set(modules_txt)), "duplicate module in modules.txt")
for m in modules_txt:
    check(os.path.isdir(os.path.join(PKG, scrub(m))), f"module folder missing for {m}")
    check(os.path.exists(os.path.join(PKG, scrub(m), "__init__.py")), f"module {m} not a package")

for name, (path, d) in own.items():
    base = os.path.dirname(path)
    mod = scrub(name)
    check(os.path.basename(path) == mod + ".json", f"{name}: json file name must be {mod}.json")
    check(d["module"] in modules_txt, f"{name}: module {d['module']} not in modules.txt")
    fields = d["fields"]
    names = [f["fieldname"] for f in fields]
    check(len(names) == len(set(names)), f"{name}: duplicate fieldnames")
    check(d["field_order"] == names, f"{name}: field_order differs from fields")
    for f in fields:
        ft = f["fieldtype"]
        check(ft in fieldtypes, f"{name}.{f['fieldname']}: unknown fieldtype {ft}")
        if ft == "Link":
            tgt = f.get("options")
            ok = tgt in own or tgt in external or (not external and tgt in BASELINE_EXTERNAL)
            check(ok, f"{name}.{f['fieldname']}: Link target {tgt!r} not found")
        if ft == "Select":
            opts = f["options"].split("\n")
            if f.get("default") not in (None, ""):
                check(f["default"] in opts, f"{name}.{f['fieldname']}: default not in options")
            non_blank = [o for o in opts if o]
            check(len(non_blank) == len(set(non_blank)), f"{name}.{f['fieldname']}: duplicate select options")
            if f.get("reqd") and f.get("default") in (None, ""):
                check(opts[0] == "", f"{name}.{f['fieldname']}: reqd Select without default should start with a blank option")
        for dep in ("depends_on", "mandatory_depends_on", "read_only_depends_on"):
            for ref in re.findall(r"doc\.(\w+)", f.get(dep, "") or ""):
                check(ref in names, f"{name}.{f['fieldname']}: {dep} references unknown field {ref}")
        if f.get("fetch_from"):
            link, _, src_field = f["fetch_from"].partition(".")
            check(link in names, f"{name}.{f['fieldname']}: fetch_from link field {link} missing")
            if link in names:
                tgt = next(x for x in fields if x["fieldname"] == link).get("options")
                if tgt in own:
                    check(src_field in [x["fieldname"] for x in own[tgt][1]["fields"]], f"{name}.{f['fieldname']}: fetch_from {f['fetch_from']} not found")
    ac = d.get("autoname", "")
    if ac.startswith("field:"):
        check(ac[6:] in names, f"{name}: autoname field {ac[6:]} missing")
    if ac.startswith("format:"):
        for ref in re.findall(r"\{(\w+)\}", ac):
            check(ref in names or ref in ("YYYY", "YY", "MM", "DD", "FY"), f"{name}: autoname format field {ref} missing")
    if d.get("title_field"):
        check(d["title_field"] in names, f"{name}: title_field missing")
    for sf in (d.get("search_fields") or "").split(","):
        if sf:
            check(sf in names, f"{name}: search field {sf} missing")
    # permissions
    levels_used = {f.get("permlevel", 0) for f in fields}
    granted = {(p_["role"], p_.get("permlevel", 0)) for p_ in d["permissions"]}
    for p_ in d["permissions"]:
        check(p_["role"] in ALLOWED_ROLES, f"{name}: permission for unknown role {p_['role']}")
    # child tables carry no permissions of their own; the parent's permlevel rows govern their high-level fields
    for lvl in (set() if d.get("istable") else levels_used - {0}):
        check(any(l == lvl and any(pp["role"] == r and pp.get("read") for pp in d["permissions"]) for r, l in granted), f"{name}: no read permission at permlevel {lvl}")
    for role, lvl in granted:
        if lvl > 0:
            check((role, 0) in granted, f"{name}: role {role} has permlevel {lvl} but no level-0 permission")
    if d.get("istable"):
        check(not d["permissions"], f"{name}: child table must not carry permissions")
    else:
        check(any(p_["role"] == "System Manager" for p_ in d["permissions"]), f"{name}: System Manager missing")
    for p_ in d["permissions"]:
        if p_.get("permlevel", 0) > 0 and p_.get("write"):
            check(any(q["role"] == p_["role"] and q.get("permlevel", 0) == 0 and q.get("write") for q in d["permissions"]), f"{name}: {p_['role']} can write permlevel {p_['permlevel']} but not level 0")
    # controller + tests
    cpath = os.path.join(base, mod + ".py")
    check(os.path.exists(cpath), f"{name}: controller missing")
    if os.path.exists(cpath):
        tree = ast.parse(open(cpath, encoding="utf-8").read())
        classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        expected = "".join(name.split())
        check(expected in classes, f"{name}: controller class {expected} not found (have {classes})")
    check(os.path.exists(os.path.join(base, f"test_{mod}.py")), f"{name}: test file missing")
    check(os.path.exists(os.path.join(base, "__init__.py")), f"{name}: __init__.py missing")

# ---------------------------------------------------------------- 4. hooks
hooks_path = os.path.join(PKG, "hooks.py")
hooks_ns = {}
exec(compile(open(hooks_path, encoding="utf-8").read(), hooks_path, "exec"), hooks_ns)
for key in ("app_name", "app_title", "app_publisher", "app_description", "app_email", "app_license", "required_apps"):
    check(key in hooks_ns, f"hooks.py: {key} missing")
check(hooks_ns.get("app_name") == APP, "hooks.py: app_name mismatch")
for key in ("before_install", "after_install", "after_migrate"):
    dotted = hooks_ns.get(key, "")
    mod_path, _, fn = dotted.rpartition(".")
    f = os.path.join(ROOT, *mod_path.split(".")) + ".py"
    ok = os.path.exists(f) and fn in [n.name for n in ast.parse(open(f, encoding="utf-8").read()).body if isinstance(n, ast.FunctionDef)]
    check(ok, f"hooks.py: {key} -> {dotted} not resolvable")
for entry in hooks_ns.get("add_to_apps_screen", []):
    dotted = entry["has_permission"]
    mod_path, _, fn = dotted.rpartition(".")
    f = os.path.join(ROOT, *mod_path.split(".")) + ".py"
    check(os.path.exists(f) and fn in open(f, encoding="utf-8").read(), f"hooks.py: has_permission {dotted} not resolvable")
for key in ("app_include_css", "app_include_js", "app_logo_url"):
    for _asset in ([hooks_ns[key]] if isinstance(hooks_ns[key], str) else hooks_ns[key]):
        rel = _asset.replace(f"/assets/{APP}/", "")
        check(os.path.exists(os.path.join(PKG, "public", rel)), f"hooks.py: {key} asset {rel} missing")
check(hooks_ns["required_apps"] == ["frappe/erpnext"], "hooks.py: required_apps should be ['frappe/erpnext']")

# ---------------------------------------------------------------- 5. workspace
ws_files = glob.glob(os.path.join(PKG, "*", "workspace", "*", "*.json"))
check(len(ws_files) == 1, "expected exactly one workspace json")
for p in ws_files:
    ws = json_docs[p]
    labels = {s["label"] for s in ws["shortcuts"]}
    for block in json.loads(ws["content"]):
        if block["type"] == "shortcut":
            check(block["data"]["shortcut_name"] in labels, f"workspace: shortcut block {block['data']['shortcut_name']} has no shortcut row")
        if block["type"] == "card":
            check(any(l["type"] == "Card Break" and l["label"] == block["data"]["card_name"] for l in ws["links"]), f"workspace: card {block['data']['card_name']} has no Card Break")
    for link in ws["links"] + ws["shortcuts"]:
        tgt = link.get("link_to")
        if tgt and (link.get("link_type") == "DocType" or link.get("type") == "DocType"):
            check(tgt in own or tgt in NATIVE_DOCTYPES, f"workspace: link to unknown doctype {tgt}")
    if FRAPPE:
        std = {"app", "creation", "docstatus", "doctype", "idx", "modified", "modified_by", "name", "owner", "standard"}
        wsd = os.path.join(FRAPPE, "frappe", "desk", "doctype")
        for dt, rows in (("workspace", [ws]), ("workspace_link", ws["links"]), ("workspace_shortcut", ws["shortcuts"])):
            with open(os.path.join(wsd, dt, dt + ".json"), encoding="utf-8") as fh:
                allowed = {f["fieldname"] for f in json.load(fh)["fields"]} | std | {"parent", "parenttype", "parentfield"}
            for row in rows:
                for k in row:
                    check(k in allowed or k == "_n", f"workspace: key {k!r} is not a field of {dt} in this Frappe checkout")
    # card break link_count must equal the links that follow it
    run = None
    for l in ws["links"]:
        if l["type"] == "Card Break":
            run = l
            run["_n"] = 0
        elif run is not None:
            run["_n"] += 1
    for l in ws["links"]:
        if l["type"] == "Card Break":
            check(l["link_count"] == l["_n"], f"workspace: Card Break {l['label']} link_count {l['link_count']} != {l['_n']}")

# ---------------------------------------------------------------- 6. install helpers reference only real doctypes
for dt in ("NXG Aluworks Settings",):
    check(dt in own, f"missing {dt}")


# ---------------------------------------------------------------- 9. Phase 2: reports, print formats, hooks, tables, imports
KNOWN = external | BASELINE_EXTERNAL
report_docs = {p: d for p, d in json_docs.items() if isinstance(d, dict) and d.get("doctype") == "Report"}
pf_docs = {p: d for p, d in json_docs.items() if isinstance(d, dict) and d.get("doctype") == "Print Format"}
report_names = {d["name"] for d in report_docs.values()}
for p, d in report_docs.items():
    base = os.path.dirname(p)
    rs = scrub(d["name"])
    check(os.path.basename(p) == rs + ".json", f"report {d['name']}: file name must be {rs}.json")
    check(d["report_type"] == "Script Report" and d["is_standard"] == "Yes", f"report {d['name']}: must be a standard Script Report")
    check(d["ref_doctype"] in own or d["ref_doctype"] in KNOWN, f"report {d['name']}: ref_doctype {d['ref_doctype']} unknown")
    for r in d["roles"]:
        check(r["role"] in ALLOWED_ROLES, f"report {d['name']}: unknown role {r['role']}")
    src = open(os.path.join(base, rs + ".py"), encoding="utf-8").read()
    check(any(isinstance(n, ast.FunctionDef) and n.name == "execute" for n in ast.parse(src).body), f"report {d['name']}: execute() missing")
    js = open(os.path.join(base, rs + ".js"), encoding="utf-8").read()
    check(f'frappe.query_reports["{d["name"]}"]' in js, f"report {d['name']}: js does not register the report name")
    check(os.path.exists(os.path.join(base, "__init__.py")), f"report {d['name']}: __init__.py missing")
    if FRAPPE:
        with open(os.path.join(FRAPPE, "frappe", "core", "doctype", "report", "report.json"), encoding="utf-8") as fh:
            allowed = {f["fieldname"] for f in json.load(fh)["fields"]} | {"creation", "docstatus", "doctype", "idx", "modified", "modified_by", "name", "owner"}
        for k in d:
            check(k in allowed, f"report {d['name']}: key {k!r} is not a Report field")
for p, d in pf_docs.items():
    check(d["doc_type"] in own or d["doc_type"] in KNOWN, f"print format {d['name']}: doc_type {d['doc_type']} unknown")
    check(d["print_format_type"] == "Jinja" and d["standard"] == "Yes" and d["custom_format"] == 1, f"print format {d['name']}: must be a standard custom Jinja format")
    try:
        import jinja2
        jinja2.Environment().parse(d["html"])
        check(True, "")
    except ImportError:
        pass
    except Exception as exc:  # noqa: BLE001
        check(False, f"print format {d['name']}: jinja syntax error {exc}")
    if FRAPPE:
        with open(os.path.join(FRAPPE, "frappe", "printing", "doctype", "print_format", "print_format.json"), encoding="utf-8") as fh:
            allowed = {f["fieldname"] for f in json.load(fh)["fields"]} | {"creation", "docstatus", "doctype", "idx", "modified", "modified_by", "name", "owner"}
        for k in d:
            check(k in allowed, f"print format {d['name']}: key {k!r} is not a Print Format field")
    # fields referenced by the sheet must exist on the survey doctype / its child
    if d["doc_type"] not in own:
        continue  # a format for a thinkNXG ERP document (Impact formats): its fields are not ours to check
    sv = {f["fieldname"] for f in own[d["doc_type"]][1]["fields"]}
    cd = {f["fieldname"] for f in own["NXG Site Measurement"][1]["fields"]} | {"idx"}
    for ref in re.findall(r"\bdoc\.(\w+)", d["html"]):
        check(ref in sv | {"name", "docstatus", "measurements", "get_formatted", "print_elevation"}, f"print format {d['name']}: doc.{ref} is not a field")
    for ref in re.findall(r"\br\.(\w+)", d["html"]):
        check(ref in cd, f"print format {d['name']}: row.{ref} is not a field of NXG Site Measurement")
ws_all = json_docs[ws_files[0]]
for l in ws_all["links"]:
    if l.get("link_type") == "Report":
        check(l["link_to"] in report_names or l["link_to"] in NATIVE_REPORTS, f"workspace: report link {l['link_to']} has no Report")
# child tables
for name, (p, d) in own.items():
    for f in d["fields"]:
        if f["fieldtype"] == "Table":
            tgt = own.get(f["options"])
            check(bool(tgt) and tgt[1].get("istable") == 1, f"{name}.{f['fieldname']}: Table options {f['options']} must be a child DocType")
    if d.get("istable"):
        check(not d.get("autoname") and not d.get("title_field"), f"{name}: child table must not define naming")
    if d.get("is_submittable"):
        check(any(f["fieldname"] == "amended_from" for f in d["fields"]), f"{name}: submittable needs amended_from")
        check(any(pp.get("submit") and pp.get("cancel") and pp.get("amend") for pp in d["permissions"]), f"{name}: submittable needs a role with submit/cancel/amend")
# hooks: scheduler + doctype_js + whitelisted api
for event, paths in hooks_ns.get("scheduler_events", {}).items():
    for dotted in paths:
        mod_path, _, fn = dotted.rpartition(".")
        f = os.path.join(ROOT, *mod_path.split(".")) + ".py"
        check(os.path.exists(f) and fn in open(f, encoding="utf-8").read(), f"hooks.py: scheduler {dotted} not resolvable")
for dt, rel in hooks_ns.get("doctype_js", {}).items():
    check(os.path.exists(os.path.join(PKG, rel)), f"hooks.py: doctype_js {rel} missing")
    check(dt in KNOWN or dt in own, f"hooks.py: doctype_js target {dt} unknown")
for api_file in sorted(glob.glob(os.path.join(PKG, "api", "*.py"))):
    if os.path.basename(api_file) == "__init__.py":
        continue
    tree = ast.parse(open(api_file, encoding="utf-8").read())
    for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]:
        decos = ast.unparse(ast.Module(body=[ast.Expr(d) for d in fn.decorator_list], type_ignores=[]))
        check("frappe.whitelist" in decos, f"api/{os.path.basename(api_file)}: {fn.name} is not whitelisted")
# every thinknxg_aluworks.* dotted reference in client scripts and python imports must resolve to a file
for p in glob.glob(os.path.join(PKG, "**", "*.py"), recursive=True) + glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True):
    text = open(p, encoding="utf-8").read()
    for mod in re.findall(r"from (thinknxg_aluworks[\w.]*) import", text):
        rel = os.path.join(ROOT, *mod.split("."))
        check(os.path.exists(rel + ".py") or os.path.isdir(rel), f"{os.path.relpath(p, ROOT)}: import {mod} not found")
    for m in re.findall(r'method: "(thinknxg_aluworks[\w.]+)"', text):
        mp, _, fn = m.rpartition(".")
        f = os.path.join(ROOT, *mp.split(".")) + ".py"
        check(os.path.exists(f) and re.search(rf"def {fn}\(", open(f, encoding="utf-8").read()) is not None, f"{os.path.relpath(p, ROOT)}: method {m} not found")

# ---------------------------------------------------------------- 7. framework test base
if FRAPPE:
    tc = os.path.join(FRAPPE, "frappe", "tests", "classes", "integration_test_case.py")
    check(os.path.exists(tc) and "class IntegrationTestCase" in open(tc, encoding="utf-8").read(), "frappe.tests.IntegrationTestCase not found in checkout")

# ---------------------------------------------------------------- 8. framework-free unit tests
env = dict(os.environ, PYTHONPATH=ROOT)
tail = []
# test_foundation*.py need a bench (frappe); everything else is framework-free. Two patterns because
# unittest accepts one fnmatch pattern and "test_fo*" would also match test_formula.py.
for pattern in ("test_[!f]*.py", "test_for*.py"):
    proc = subprocess.run(
        [sys.executable, "-I", "-m", "unittest", "discover", "-s", os.path.join(PKG, "tests"), "-t", ROOT, "-p", pattern],
        capture_output=True, text=True, cwd=ROOT, env={**env, "PYTHONPATH": ROOT},
    )
    tail += (proc.stderr or proc.stdout).strip().splitlines()[-3:]
    check(proc.returncode == 0, f"unit tests ({pattern}) failed:\n" + proc.stderr[-1500:])

# ---------------------------------------------------------------- 9. browser scripts (needs node; skipped without it)
NODE = shutil.which("node")
js_files = sorted(glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True))
check(os.path.exists(os.path.join(PKG, "public", "js", "nxg_drawing_editor.js")), "public/js/nxg_drawing_editor.js missing")
for p in js_files:
    text = open(p, encoding="utf-8").read()
    for asset in re.findall(r"/assets/thinknxg_aluworks/([\w./-]+\.js)", text):
        check(os.path.exists(os.path.join(PKG, "public", asset)), f"{os.path.relpath(p, ROOT)}: asset {asset} not found under public/")
if NODE:
    for p in js_files:
        proc = subprocess.run([NODE, "--check", p], capture_output=True, text=True)
        check(proc.returncode == 0, f"{os.path.relpath(p, ROOT)}: JavaScript syntax error: {proc.stderr[:400]}")
    model_test = os.path.join(PKG, "tests", "js", "test_editor_model.js")
    if os.path.exists(model_test):
        proc = subprocess.run([NODE, model_test], capture_output=True, text=True)
        check(proc.returncode == 0, "editor model test failed:\n" + (proc.stderr or proc.stdout)[-800:])
        tail.append("js: " + (proc.stdout.strip().splitlines() or ["?"])[-1])
else:
    tail.append("js: node not found, skipped")

print(f"checks run: {checks}   failures: {len(failures)}")
print("unit tests:", " | ".join(tail))
for f in failures:
    if f:
        print(" FAIL:", f)
sys.exit(1 if any(failures) else 0)
