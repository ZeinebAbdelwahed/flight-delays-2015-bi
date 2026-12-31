"""Page Routes (which routes? does distance matter?) and the airport tooltip page used by both maps."""
import json, os
from pbir import *
SRC = "ee6c0b7e6b6b0390e648"  # Annulations: banner, navigation, slicers and card style come from here
HEIGHT = 1080
RT, DS = "Routes", "Tranches distance"
noax = dict(showAxisTitle=False)
every = lambda m=None: {"data": [{"dataViewWildcard": {"matchingOption": 1}}], **({"metadata": m} if m else {})}
def dump(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
def load(p): return json.load(open(p, encoding="utf-8-sig"))
src = lambda k, a, c: {k: {"Expression": {"SourceRef": {"Source": a}}, "Property": c}}
def top10(name, measure):
    return {"name": name, "field": fld("Column", RT, "Route"), "type": "TopN", "filter": {"Version": 2, "From": [
        {"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {"Version": 2, "From": [{"Name": "r", "Entity": RT, "Type": 0}, {"Name": "f", "Entity": F, "Type": 0}],
            "Select": [{**src("Column", "r", "Route"), "Name": "field"}], "OrderBy": [{"Direction": 2, "Expression": src("Measure", "f", measure)}], "Top": 10}}}},
        {"Name": "r", "Entity": RT, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [src("Column", "r", "Route")], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}
kept = {"name": "v2routkeptroutes0000", "field": fld("Measure", F, "Route retenue"), "type": "Advanced",  # flights threshold
        "filter": {"Version": 2, "From": [{"Name": "f", "Entity": F, "Type": 0}],
                   "Where": [{"Condition": {"Comparison": {"ComparisonKind": 0, "Left": src("Measure", "f", "Route retenue"), "Right": {"Literal": {"Value": "1L"}}}}}]}}
def bars(m, c): return {"properties": {"dataBars": {"positiveColor": color(c), "negativeColor": color("#6F93B8"), "axisColor": color("#C8C8C8"), "reverseDirection": lit(False), "hideText": lit(False)}}, "selector": {"metadata": ref(m)}}
icon = {"properties": {"icon": {"kind": "Icon", "layout": lit("Before"), "verticalAlignment": lit("Middle"), "value": mexpr("Icône ponctualité")}}, "selector": every(ref("On-Time %"))}
WIDTHS = {f"{RT}.Route": 110.0, f"{RT}.Villes": 225.0, ref("Avg Arrival Delay"): 160.0, ref("Delay Rate %"): 110.0, ref("On-Time %"): 110.0, ref("Total Flights"): 110.0, ref("Distance moyenne (km)"): 105.0}
items = [
    visual("v2rout00delayed00000", "tableEx", (184, 140, 1000, 450), 1000,
        {"Values": [C(RT, "Route", "Route"), C(RT, "Villes", "Villes"), M("Avg Arrival Delay", "Retard moyen (min)"), M("Delay Rate %", "Taux de retard"), M("On-Time %", "Ponctualité"), M("Total Flights", "Vols"), M("Distance moyenne (km)", "Distance (km)")]},
        {"grid": [props(rowPadding=6, gridVertical=False, textSize=10.0)], "columnHeaders": [props(bold=True, fontColor=NAVY, fontSize=10.0, wordWrap=True, autoSizeColumnWidth=False)], "columnWidth": [props(k, value=w) for k, w in WIDTHS.items()],
         "values": [props(fontSize=10.0), icon], "columnFormatting": [bars("Avg Arrival Delay", "#E08A8A"), bars("Total Flights", PALE)], "total": [props(totals=False)]},
        head("Quelles routes sont les plus en retard ?", mexpr("Sous-titre table routes")), sort=(fld("Measure", F, "Avg Arrival Delay"), "Descending"), filters=[top10("v2routtopdelayed0000", "Tri retard route"), kept]),
    visual("v2rout00distance0000", "lineChart", (1204, 140, 694, 450), 1100,
        {"Category": [C(DS, "Distance", "Distance")], "Y": [M("On-Time %")], "Tooltips": [M("Total Flights", "Vols"), M("Avg Arrival Delay"), M("Cancel Rate %")]},
        {"dataPoint": [props(fill=NAVY), props(ref("On-Time %"), fill=NAVY)], "legend": [props(show=False)], "categoryAxis": [props(show=True, fontSize=10.0, **noax)],
         "valueAxis": [props(show=True, start=0.5, end=1.0, **noax)], "lineStyles": [props(strokeWidth=3, showMarker=True, markerSize=8, lineChartType="linear")],
         "labels": [props(show=True, labelPosition="Above", color=NAVY, bold=True, fontSize=11.0)]},
        head("La distance joue-t-elle sur le retard ?", "ponctualité en % des vols programmés · distance du vol en km"), sort=(fld("Column", DS, "Distance"), "Ascending")),
    visual("v2rout00busiest00000", "columnChart", (184, 610, 1714, 450), 1200,
        {"Category": [C(RT, "Route", "Route")], "Y": [M("Total Flights", "Vols")], "Tooltips": [M("On-Time %"), M("Avg Arrival Delay"), M("Distance moyenne (km)", "Distance (km)")]},
        {"dataPoint": [props(fill=NAVY), props(defaultColor=NAVY)], "legend": [props(show=False)], "categoryAxis": [props(show=True, innerPadding=35.0, fontSize=11.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, start=0.0, **noax)],
         "labels": [props(show=True, labelPosition="OutsideEnd", labelDisplayUnits=1.0, color=NAVY, bold=True, fontSize=11.0)]},
        head("Quelles routes sont les plus fréquentées ?", "top 10 par nombre de vols opérés · une route = un seul sens"), sort=(fld("Measure", F, "Total Flights"), "Descending"), filters=[top10("v2routtopbusiest0000", "Total Flights")]),
]
# banner, navigation and slicers (same sync groups) from Annulations; the KPI card keeps the same style
for p in os.listdir(os.path.join(ROOT, SRC, "visuals")):
    v = load(os.path.join(ROOT, SRC, "visuals", p, "visual.json")); t = v["visual"]["visualType"]
    if p.startswith("v2"): continue
    n = {"textbox": "banner", "pageNavigator": "navigator", "shape": "bannerback", "cardVisual": "kpirail"}.get(t) or ("slicermonth" if "month_name" in json.dumps(v) else "slicerairline")
    v["name"] = f"v2rout00{n}".ljust(20, "0")
    if t == "cardVisual":
        q = v["visual"]; KPI = [("Nombre de routes", "Nombre de routes"), ("Route la plus fréquentée", "Route la plus fréquentée"), ("Route la plus en retard", "Route la plus en retard")]
        q["query"]["queryState"]["Data"]["projections"] = [M(m, n) for m, n in KPI]
        q["objects"]["value"] = [o for o in q["objects"]["value"] if "metadata" not in o.get("selector", {})] + [props(ref("Nombre de routes"), labelDisplayUnits=1.0)] + [props(ref(m), fontSize=15.0) for m, _ in KPI[1:]]
    items.append(v)
for i, m in enumerate(["Sous-titre nombre de routes", "Sous-titre route fréquentée", "Sous-titre route en retard"]):
    items.append(visual(f"v2rout00kpisub{i:06d}", "textbox", (24, 316 + 248 * i + 166, 138, 24), 5000 + i, objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
        container={**bare(), "title": [props(show=True, text=mexpr(m), fontSize=8.0, fontColor="#5F6B7A", alignment="center", titleWrap=True)], "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]}))
write(ROUTES, items)
g = load(os.path.join(ROOT, SRC, "page.json"))
dump({**g, "name": ROUTES, "displayName": "Routes", "displayOption": "FitToPage", "height": HEIGHT}, os.path.join(ROOT, ROUTES, "page.json"))
# --- airport tooltip: small hidden page, filtered by the airport under the cursor
D0 = {"id": "default"}
def tipcards(name, y, z, ms):
    return visual(name, "cardVisual", (8, y, 344, 62), z, {"Data": ms},
        {"layout": [props(style="Cards", cellPadding=4)], "value": [props(D0, horizontalAlignment="center", fontSize=11.0, bold=True, fontColor=NAVY)] + [props(ref(m), labelDisplayUnits=1.0) for m in ("Total Flights", "Cancelled Flights")],
         "label": [props(D0, fontSize=7.0)], "padding": [props(D0, paddingUniform=2)]}, {**bare(), "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]})
tip = [
    visual("v2tipp00title0000000", "textbox", (8, 4, 344, 26), 100, objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
        container={**bare(), "title": [props(show=True, text=mexpr("Titre aéroport"), fontSize=11.0, bold=True, fontColor=NAVY)], "padding": [props(top=0.0, bottom=0.0, left=4.0, right=0.0)]}),
    tipcards("v2tipp00kpi000000000", 32, 200, [M("Total Flights", "Vols"), M("On-Time %", "Ponctualité"), M("Avg Departure Delay", "Retard dép. (min)")]),
    tipcards("v2tipp00kpi100000000", 96, 210, [M("Cancelled Flights"), M("Cancel Rate %"), M("Motif principal annulation", "Motif principal")]),
    visual("v2tipp00month0000000", "lineChart", (8, 162, 344, 104), 300, {"Category": [C(D, "month", "Mois")], "Y": [M("On-Time %")]},
        {"dataPoint": [props(fill=NAVY)], "legend": [props(show=False)], "categoryAxis": [props(show=True, axisType="Scalar", start=1.0, end=12.0, fontSize=7.0, **noax)], "valueAxis": [props(show=True, fontSize=7.0, **noax)],
         "lineStyles": [props(strokeWidth=2, showMarker=True, markerSize=3, lineChartType="linear")]},
        {**bare(), "title": [props(show=True, text="Ponctualité par mois (1 à 12)", fontSize=8.0, fontColor=NAVY)], "padding": [props(top=0.0, bottom=0.0, left=4.0, right=4.0)]}),
]
write(TIP, tip)
dump({"$schema": g["$schema"], "name": TIP, "displayName": "Info-bulle aéroport", "displayOption": "ActualSize", "height": 270, "width": 360, "type": "Tooltip", "visibility": "HiddenInViewMode"}, os.path.join(ROOT, TIP, "page.json"))
pp = os.path.join(ROOT, "pages.json"); o = load(pp)
o["pageOrder"] = [x for x in o["pageOrder"] if x not in (ROUTES, TIP)] + [ROUTES, TIP]; dump(o, pp)
print("Routes:", len(items), "visuals, tooltip:", len(tip))
