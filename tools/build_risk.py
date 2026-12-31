"""Page Risque de retard: does the predicted risk match reality, and who / where / when is it high? (ml/, October-December)"""
from pbir import *
SRC, HEIGHT = ROUTES, 1080  # banner, navigation, slicers and card style come from Routes
PR, DT = "flights_dw fact_delay_prediction", "flights_dw dim_time"
RISK, REAL, NB = "Risque prédit moyen", "Retard observé", "Vols évalués"
noax = dict(showAxisTitle=False)
def load(p): return json.load(open(p, encoding="utf-8-sig"))
def dump(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
src = lambda k, a, c: {k: {"Expression": {"SourceRef": {"Source": a}}, "Property": c}}
def cond(name, kind, table, column, op, value):  # visual filter: column or measure compared with a number
    return {"name": name, "field": fld(kind, table, column), "type": "Advanced", "filter": {"Version": 2, "From": [{"Name": "x", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"Comparison": {"ComparisonKind": op, "Left": src(kind, "x", column), "Right": {"Literal": {"Value": f"{value}L"}}}}}]}}
def bars(m, c): return {"properties": {"dataBars": {"positiveColor": color(c), "negativeColor": color("#6F93B8"), "axisColor": color("#C8C8C8"), "reverseDirection": lit(False), "hideText": lit(False)}}, "selector": {"metadata": ref(m)}}
WIDTHS = {f"{AP}.airport_code": 110.0, f"{AP}.city": 230.0, ref(RISK): 210.0, ref(REAL): 210.0, ref(NB): 180.0}
items = [
    visual("v2risk00classes00000", "clusteredColumnChart", (184, 140, 1000, 450), 1000,
        {"Category": [C(PR, "risk_class", "Classe de risque")], "Y": [M(RISK, "Risque prédit"), M(REAL, "Retard observé")], "Tooltips": [M(NB), M("Part des vols évalués")]},
        {"dataPoint": [props(ref(RISK), fill=NAVY), props(ref(REAL), fill=RED)], "legend": [props(show=True, position="Top", fontSize=12.0)],
         "categoryAxis": [props(show=True, innerPadding=30.0, fontSize=14.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, start=0.0, **noax)],
         "labels": [props(show=True, labelPosition="OutsideEnd", bold=True, fontSize=16.0, labelPrecision=1)]},
        head("Le risque prédit correspond-il au retard observé ?", mexpr("Sous-titre classes de risque")), sort=(fld("Column", PR, "risk_class"), "Ascending")),
    visual("v2risk00hours0000000", "lineChart", (1204, 140, 694, 450), 1100,
        {"Category": [C(DT, "hour", "Heure")], "Y": [M(RISK, "Risque prédit"), M(REAL, "Retard observé")], "Tooltips": [M(NB)]},
        {"dataPoint": [props(ref(RISK), fill=NAVY), props(ref(REAL), fill=RED)], "legend": [props(show=True, position="Top", fontSize=12.0)], "categoryAxis": [props(show=True, axisType="Scalar", start=5.0, end=23.0, fontSize=10.0, **noax)],
         "valueAxis": [props(show=True, start=0.0, labelPrecision=0, **noax)], "lineStyles": [props(strokeWidth=3, showMarker=True, markerSize=6, lineChartType="linear")]},
        head("À quelle heure le risque est-il le plus élevé ?", "selon l'heure de départ prévue, de 5 h à 23 h"), sort=(fld("Column", DT, "hour"), "Ascending"), filters=[cond("v2riskhours000000000", "Column", DT, "hour", 2, 5)]),
    visual("v2risk00airlines0000", "clusteredBarChart", (184, 610, 694, 450), 1200,
        {"Category": [C(AL, "airline_name", "Compagnie")], "Y": [M(RISK, "Risque prédit")], "Tooltips": [M(REAL), M(NB)]},
        {"dataPoint": [props(fill=NAVY), props(defaultColor=NAVY)], "legend": [props(show=False)], "categoryAxis": [props(show=True, maxMarginFactor=40, innerPadding=20.0, preferredCategoryWidth=20.0, fontSize=10.0, **noax)],
         "valueAxis": [props(show=False, gridlineShow=False, start=0.0, **noax)], "labels": [props(show=True, labelPosition="OutsideEnd", color=NAVY, bold=True, fontSize=10.0, labelPrecision=1)]},
        head("Quelles compagnies sont les plus à risque ?", "risque prédit moyen par compagnie"), sort=(fld("Measure", F, RISK), "Descending")),
    visual("v2risk00airports0000", "tableEx", (898, 610, 1000, 450), 1300,
        {"Values": [C(AP, "airport_code", "Aéroport"), C(AP, "city", "Ville"), M(RISK, "Risque prédit"), M(REAL, "Retard observé"), M(NB, "Vols évalués")]},
        {"grid": [props(rowPadding=6, gridVertical=False, textSize=10.0)], "columnHeaders": [props(bold=True, fontColor=NAVY, fontSize=10.0, wordWrap=True, autoSizeColumnWidth=False)], "columnWidth": [props(k, value=w) for k, w in WIDTHS.items()],
         "values": [props(fontSize=10.0)], "columnFormatting": [bars(RISK, "#9DB8D3"), bars(REAL, "#E08A8A")], "total": [props(totals=False)]},
        head("Quels aéroports de départ sont les plus à risque ?", "top 10 par risque prédit, parmi les 50 aéroports les plus fréquentés"), sort=(fld("Measure", F, RISK), "Descending"), filters=[cond("v2risktopairports000", "Measure", F, "Aéroport à risque retenu", 0, 1)]),
]
KPI = [(NB, "Vols évalués"), (RISK, "Risque prédit moyen"), (REAL, "Retard observé"), ("Vols à risque élevé", "Vols à risque élevé")]
SUBS = ["d'octobre à décembre", "avant le départ", "vols arrivés, octobre-décembre", mexpr("Sous-titre risque élevé")]
STEP = 744 / len(KPI)
for d in os.listdir(os.path.join(ROOT, SRC, "visuals")):
    v = load(os.path.join(ROOT, SRC, "visuals", d, "visual.json")); t = v["visual"]["visualType"]
    n = {"pageNavigator": "navigator", "shape": "bannerback", "cardVisual": "kpirail", "slicer": "slicermonth" if "month_name" in json.dumps(v) else "slicerairline"}.get(t) or ("banner" if t == "textbox" and v["position"]["y"] == 40 else None)
    if not n: continue
    v["name"] = f"v2risk00{n}".ljust(20, "0")
    if t == "cardVisual":
        q = v["visual"]; q["query"]["queryState"]["Data"]["projections"] = [M(m, n) for m, n in KPI]
        for o in q["objects"]["layout"]:
            if "rowCount" in o["properties"]: o["properties"]["rowCount"] = lit(len(KPI))
        q["objects"]["value"] = [o for o in q["objects"]["value"] if "metadata" not in o.get("selector", {})] + [props(ref(m), labelDisplayUnits=1.0, fontSize=17.0) for m in (NB, "Vols à risque élevé")]
    if n == "slicermonth":  # only the months that have predictions
        v["filterConfig"] = {"filters": [cond("v2riskmonths00000000", "Column", D, "month", 2, 10)]}
    items.append(v)
for i, s in enumerate(SUBS):
    items.append(visual(f"v2risk00kpisub{i:06d}", "textbox", (24, round(316 + STEP * i + 134), 138, 24), 5000 + i, objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
        container={**bare(), "title": [props(show=True, text=s, fontSize=8.0, fontColor="#5F6B7A", alignment="center", titleWrap=True)], "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]}))
write(RISKP, items)
g = load(os.path.join(ROOT, SRC, "page.json"))
dump({**g, "name": RISKP, "displayName": "Risque de retard", "displayOption": "FitToPage", "height": HEIGHT}, os.path.join(ROOT, RISKP, "page.json"))
pp = os.path.join(ROOT, "pages.json"); o = load(pp); order = [x for x in o["pageOrder"] if x != RISKP]; order.insert(order.index(TIP), RISKP); o["pageOrder"] = order; dump(o, pp)
print("Risque de retard:", len(items), "visuals")
