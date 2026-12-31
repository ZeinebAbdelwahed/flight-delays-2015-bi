"""Small helpers to write PBIR visuals (used by build_*.py)."""
import json, os, shutil
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Flights_Performance.Report", "definition", "pages")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
F, D = "flights_dw fact_flight_performance", "flights_dw dim_date"
AL, AP, CA = "flights_dw dim_airline", "flights_dw dim_airport", "flights_dw dim_delay_cause"
NAVY, RED, PALE, GREY = "#1F3A5F", "#C00000", "#B7C7D9", "#7F7F7F"

def lit(v):
    if isinstance(v, bool): s = "true" if v else "false"
    elif isinstance(v, int): s = f"{v}L"
    elif isinstance(v, float): s = f"{v:g}D"
    else: s = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}
def color(c): return {"solid": {"color": c if isinstance(c, dict) else lit(c)}}
def fld(kind, t, p): return {kind: {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}
def mexpr(p, t=F): return {"expr": fld("Measure", t, p)}
# French display names of the measures (used when a visual gives no name of its own)
FR = {"Total Flights": "Vols", "On-Time %": "Ponctualité", "Delay Rate %": "Taux de retard", "Avg Departure Delay": "Retard moyen au départ (min)",
      "Avg Arrival Delay": "Retard moyen à l'arrivée (min)", "Diverted Flights": "Vols déroutés", "Total Delay Minutes": "Minutes de retard",
      "Delayed Flights": "Vols en retard (15 min et +)", "Delay Minutes per Flight": "Minutes de retard par vol", "Cancelled Flights": "Vols annulés",
      "Cancel Rate %": "Taux d'annulation", "Top Cancel Reason": "Motif principal"}
def M(p, name=None, t=F): return _proj("Measure", t, p, name or FR.get(p))
def C(t, p, name=None): return {**_proj("Column", t, p, name), "active": True}
def _proj(k, t, p, name):
    o = {"field": fld(k, t, p), "queryRef": f"{t}.{p}", "nativeQueryRef": p}
    if name: o["displayName"] = name
    return o
def props(sel=None, **kw):
    o = {"properties": {k: (v if isinstance(v, dict) else color(v) if k.lower().endswith("color") or k == "fill" else lit(v)) for k, v in kw.items()}}
    if sel is not None: o["selector"] = {"metadata": sel} if isinstance(sel, str) else sel
    return o
def ref(p, t=F): return f"{t}.{p}"
def head(title=None, sub=None, **extra):
    o = {"title": [props(show=bool(title), **({"text": title} if title else {}))],
         "subTitle": [props(show=bool(sub), **({"text": sub} if sub else {}))]}
    o.update(extra); return o
def bare(): return {**head(), "background": [props(show=False)], "border": [props(show=False)], "dropShadow": [props(show=False)], "visualHeader": [props(show=False)]}
def visual(name, vtype, box, z, roles=None, objects=None, container=None, sort=None, filters=None):
    x, y, w, h = box
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if sort: v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], **({} if vtype == "tableEx" else {"isDefaultSort": False})}
    if vtype == "tableEx":  # Desktop hides table fields that are not flagged active
        for p in v["query"]["queryState"]["Values"]["projections"]: p["active"] = True
    if objects: v["objects"] = objects
    v["visualContainerObjects"] = container or head(); v["drillFilterOtherVisuals"] = True
    o = {"$schema": SCHEMA, "name": name, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": v}
    if filters: o["filterConfig"] = {"filters": filters}
    return o
def write(page, items, remove=()):
    base = os.path.join(ROOT, page, "visuals")
    for r in remove: shutil.rmtree(os.path.join(base, r), ignore_errors=True)
    for o in items:
        d = os.path.join(base, o["name"]); os.makedirs(d, exist_ok=True)
        json.dump(o, open(os.path.join(d, "visual.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
def narrative(name, box, z, title, lines, note=None):
    """Smart-narrative text: lines are lists of str | (measure, format or None)."""
    vals, paras, n = [], [], 0
    st = lambda **k: {"fontFamily": "Segoe UI", "fontSize": "11pt", "color": "#263B59", **k}
    paras.append({"textRuns": [{"value": title, "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "12pt", "color": NAVY}}]})
    for line in lines:
        runs = []
        for part in line:
            if isinstance(part, str): runs.append({"value": part, "textStyle": st()}); continue
            n += 1; vid = f"{name[:12]}{n:08d}"
            p = {"expr": mexpr(part[0])}
            if part[1]: p["formatString"] = lit(part[1])
            vals.append({"properties": p, "selector": {"id": vid}})
            runs.append({"value": {"propertyIdentifier": {"objectName": "values", "propertyName": "expr"}, "selector": {"id": vid}}, "textStyle": st(fontWeight="bold", color=NAVY)})
        paras.append({"textRuns": runs})
    if note: paras.append({"textRuns": [{"value": note, "textStyle": st(fontSize="8pt", color=GREY, fontStyle="italic")}]})
    return visual(name, "textbox", box, z, objects={"general": [{"properties": {"paragraphs": paras}}], "values": vals},
                  container={**head(), "background": [props(show=True, color="#FFFFFF", transparency=0.0)]})

# Page Routes, and the hidden tooltip page shown when hovering an airport on the maps
ROUTES, TIP = "c7e2a90d41b85f36e1d4", "a1b0e5c7d94f2836e0b2"
RISKP = "f3d8b1a64c7e29500b8a"  # page Risque de retard
AIRPORT_TIP = {"visualTooltip": [props(show=True, type="Canvas", section=TIP)]}

# Fixed palette of the delay causes, identical on every page (Autres = Météo + Sécurité)
CAUSES = {"Avion en retard": NAVY, "Compagnie": RED, "Système aérien": "#E8742A", "Autres": "#A6A6A6"}
# Same colour for the same cause; Météo has its own blue here because it is the main cancellation reason
REASONS = {"Météo": "#4A90C2", "Compagnie": RED, "Système aérien": "#E8742A", "Sécurité": "#A6A6A6"}
CR = "flights_dw dim_cancel_reason"
def cause_fills(table=CA, column="Cause groupée", palette=None):
    return [props({"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": fld("Column", table, column), "Right": {"Literal": {"Value": f"'{k}'"}}}}}]}, fill=c) for k, c in (palette or CAUSES).items()]
def rail(page, name, height, extra=(), decimals=()):
    """KPI rail: one card visual, so every KPI has the same style. extra = KPIs over arrived flights,
    each with its denominator as a subtitle at the bottom of its card."""
    p = os.path.join(ROOT, page, "visuals", name, "visual.json"); v = json.load(open(p, encoding="utf-8-sig")); q = v["visual"]
    data = [d for d in q["query"]["queryState"]["Data"]["projections"] if d["nativeQueryRef"] not in extra] + [M(e) for e in extra]
    q["query"]["queryState"]["Data"]["projections"] = data
    for d in data: d["displayName"] = FR.get(d["nativeQueryRef"], d["nativeQueryRef"])
    v["position"].update(y=316, height=height)
    for o in q["objects"]["layout"]:
        if "rowCount" in o["properties"]: o["properties"]["rowCount"] = lit(len(data))
    keep = [o for o in q["objects"]["value"] if o.get("selector", {}).get("metadata") not in decimals]
    q["objects"]["value"] = keep + [props(k, labelPrecision=n) for k, n in dict(decimals).items()]
    json.dump(v, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    step, n, out = height / len(data), len(data) - len(extra), []
    for i in range(len(extra)):
        c = {**bare(), "title": [props(show=True, text=mexpr("Sous-titre vols arrivés"), fontSize=8.0, fontColor="#5F6B7A", alignment="center", titleWrap=True)],
             "padding": [props(top=0.0, bottom=0.0, left=2.0, right=2.0)]}
        out.append(visual(f"v2{page[:6]}kpisub{i:06d}", "textbox", (22, round(316 + step * (n + i + 1) - 35), 142, 34), 5000 + i,
                          objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]}, container=c))
    return out
