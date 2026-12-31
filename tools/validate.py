"""Validate a .pbip project: JSON parses, PBIR names, field references vs TMDL model, layout overlaps.
Usage: python -I validate.py <project dir>   (TMDL parse check is done separately with TOM)
"""
import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1])
REP = next(ROOT.glob("*.Report")); SM = next(ROOT.glob("*.SemanticModel"))
errors, warnings, info = [], [], []

# 1. every JSON parses (UTF-8, no BOM)
jfiles = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in (".json", ".pbir", ".pbism", ".pbip") or p.name == ".platform"]
for p in jfiles:
    raw = p.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"BOM in {p.relative_to(ROOT)}")
    try:
        json.loads(raw.decode("utf-8-sig"))
    except Exception as e:
        errors.append(f"JSON parse error {p.relative_to(ROOT)}: {e}")
info.append(f"{len(jfiles)} JSON files parsed")

# 2. model objects from TMDL (light parser: tables, columns, measures)
model = {}
for t in (SM / "definition" / "tables").glob("*.tmdl"):
    txt = t.read_text(encoding="utf-8")
    tm = re.search(r"^table\s+('(?:[^']|'')+'|\S+)", txt, re.M)
    tname = tm.group(1).strip("'").replace("''", "'")
    objs = {"column": set(), "measure": set()}
    for kind, name in re.findall(r"^\t(column|measure)\s+('(?:[^']|'')+'|[^\s=]+)", txt, re.M):
        objs[kind].add(name.strip("'").replace("''", "'"))
    model[tname] = objs
info.append(f"model: {len(model)} tables, {sum(len(v['measure']) for v in model.values())} measures")

# 3. walk visuals: field refs, names, positions
name_re = re.compile(r"^[\w-]+$")
pages = json.loads((REP / "definition/pages/pages.json").read_text(encoding="utf-8"))
refs_checked = 0
for pid in pages["pageOrder"]:
    pdir = REP / "definition/pages" / pid
    if not pdir.exists():
        errors.append(f"pageOrder lists missing page {pid}"); continue
    page = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
    if page["name"] != pid or not name_re.match(pid):
        errors.append(f"bad page name {pid}")
    boxes = []
    for vdir in sorted((pdir / "visuals").iterdir()):
        v = json.loads((vdir / "visual.json").read_text(encoding="utf-8"))
        if v["name"] != vdir.name or not name_re.match(v["name"]):
            errors.append(f"visual folder/name mismatch {pid}/{vdir.name}")
        def walk(o, path=""):
            global refs_checked
            if isinstance(o, dict):
                for kind in ("Column", "Measure"):
                    if kind in o and isinstance(o[kind], dict) and "Property" in o[kind]:
                        sr = o[kind].get("Expression", {}).get("SourceRef", {})
                        ent = sr.get("Entity")
                        if ent:
                            refs_checked += 1
                            if ent not in model:
                                errors.append(f"{page['displayName']}/{v['name']}: unknown table '{ent}'")
                            elif o[kind]["Property"] not in model[ent][kind.lower()]:
                                errors.append(f"{page['displayName']}/{v['name']}: {kind} '{ent}'[{o[kind]['Property']}] not in model")
                for k, x in o.items(): walk(x, path + "/" + k)
            elif isinstance(o, list):
                for x in o: walk(x, path)
        walk(v)
        # entity aliases used in filters must be declared in From
        for f in v.get("filterConfig", {}).get("filters", []):
            ftxt = json.dumps(f["filter"])
            declared = set(re.findall(r'"Name": "([^"]+)"', ftxt))
            used = set(re.findall(r'"Source": "([^"]+)"', ftxt))
            if used - declared:
                errors.append(f"{page['displayName']}/{v['name']}: filter uses undeclared source {used - declared}")
        pos = v["position"]
        vt = v["visual"]["visualType"]
        boxes.append((vt, v["name"], pos["x"], pos["y"], pos["x"] + pos["width"], pos["y"] + pos["height"]))
        if pos["x"] < 0 or pos["y"] < 0 or pos["x"] + pos["width"] > page["width"] + 0.5 or pos["y"] + pos["height"] > page["height"] + 0.5:
            errors.append(f"{page['displayName']}/{v['name']} ({vt}) outside the page")
        # technical names shown: column projections without displayName
        for role in v["visual"].get("query", {}).get("queryState", {}).values():
            for pr in role["projections"]:
                if "Column" in pr["field"] and "displayName" not in pr:
                    warnings.append(f"{page['displayName']}/{v['name']}: column {pr['field']['Column']['Property']} shown without friendly name")
        # automatic subtitles
        vco = v["visual"].get("visualContainerObjects", {})
        st = vco.get("subTitle")
        if vt not in ("shape", "textbox") and not st:
            warnings.append(f"{page['displayName']}/{v['name']} ({vt}): no subtitle setting (theme shows an automatic subtitle)")
    # overlaps (header band shape is a background layer: title + navigator sit on it by design)
    content = [b for b in boxes if b[0] != "shape"]
    for i in range(len(content)):
        for j in range(i + 1, len(content)):
            a, c = content[i], content[j]
            ox = min(a[4], c[4]) - max(a[2], c[2]); oy = min(a[5], c[5]) - max(a[3], c[3])
            if ox > 0.5 and oy > 0.5:
                errors.append(f"{page['displayName']}: overlap {a[0]} {a[1]} / {c[0]} {c[1]} ({ox:.0f}x{oy:.0f}px)")
    info.append(f"page {page['displayName']}: {len(boxes)} visuals")

# 4. slicers synced
groups = {}
for vj in REP.rglob("visual.json"):
    v = json.loads(vj.read_text(encoding="utf-8"))
    if v["visual"]["visualType"] == "slicer":
        g = v["visual"].get("syncGroup", {}).get("groupName", "<none>")
        groups.setdefault(g, 0); groups[g] += 1
info.append(f"slicer sync groups: {groups}")
if any(n != len(pages["pageOrder"]) for n in groups.values()) or "<none>" in groups:
    errors.append(f"slicers not synced on every page: {groups}")
info.append(f"{refs_checked} field references checked")

print("\n".join("INFO  " + x for x in info))
print("\n".join("WARN  " + x for x in warnings) or "WARN  none")
print("\n".join("ERROR " + x for x in errors) or "ERROR none")
sys.exit(1 if errors else 0)
