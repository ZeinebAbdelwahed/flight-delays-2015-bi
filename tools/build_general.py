"""Page General, v2."""
import json, os
from pbir import *
P = "044ee720485ca587e446"
items = []
WHITE = [props({"id": "default"}, show=True, fillColor="#FFFFFF", transparency=0.0)]
CLEAR = [props({"id": "default"}, show=True, fillColor="#FFFFFF", transparency=100.0)]
CAREA = [props({"id": "default"}, show=True, backgroundFillColor="#FFFFFF", backgroundTransparency=100.0)]
WAREA = [props(show=True, backgroundFillColor="#FFFFFF", backgroundTransparency=0.0), props({"id": "default"}, show=True, backgroundFillColor="#FFFFFF", backgroundTransparency=0.0)]
# --- KPI rail: value, change vs previous month, 12-month sparkline
kpis = [("Total Flights", "Vols opérés", "Libellé var vols", None), ("On-Time %", "Ponctualité", "Libellé var ponctualité", "Couleur var ponctualité"),
        ("Avg Arrival Delay", "Retard arrivée", "Libellé var retard", "Couleur var retard"), ("Cancel Rate %", "Taux d'annulation", "Libellé var annulation", "Couleur var annulation")]
H, G = 176, 13.3
for i, (m, label, var, col) in enumerate(kpis):
    y = round(316 + i * (H + G), 1); D0 = {"id": "default"}
    z = 2000 + 10 * i
    items.append(visual(f"v2general0kpi{i}back000", "textbox", (22, y, 142, H), z, objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
        container={**head(), "background": [props(show=True, color="#FFFFFF", transparency=0.0)]}))
    items.append(visual(f"v2general0kpi{i}card000", "cardVisual", (22, y + 2, 142, 72), z + 1, {"Data": [M(m, label)]},
        {"value": [props(D0, horizontalAlignment="center", fontSize=20.0, **({"labelPrecision": 2} if m == "Total Flights" else {}))], "label": [props(D0, textWrap=True, fontSize=10.0)],
         "outline": [props(D0, show=False)], "fillCustom": WHITE, "cardCalloutArea": WAREA, "layout": [props(style="Cards", cellPadding=0, backgroundShow=False)]}, bare()))
    items.append(visual(f"v2general0kpi{i}vari000", "cardVisual", (22, y + 72, 142, 28), z + 2, {"Data": [M(var)]},
        {"value": [props(D0, horizontalAlignment="center", fontSize=9.0, fontColor=color(mexpr(col)) if col else NAVY)],
         "label": [props(D0, show=False)], "outline": [props(D0, show=False)], "fillCustom": WHITE, "cardCalloutArea": WAREA, "layout": [props(style="Cards", cellPadding=0, backgroundShow=False)]}, bare()))
    items.append(visual(f"v2general0kpi{i}line000", "lineChart", (26, y + 100, 134, H - 104), z + 3, {"Category": [C(D, "month", "Mois")], "Y": [M(m, label)]},
        {"categoryAxis": [props(show=False, showAxisTitle=False, axisType="Scalar", start=1.0, end=12.0)], "valueAxis": [props(show=False, showAxisTitle=False, gridlineShow=False)], "legend": [props(show=False)],
         "dataPoint": [props(ref(m), fill=NAVY if i < 2 else RED)], "lineStyles": [props(strokeWidth=2, showMarker=False, lineChartType="linear")]},
        {**bare(), "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]}))
# --- combo
items.append(visual("v2general0combo0000", "lineClusteredColumnComboChart", (184, 140, 640, 450), 3000,
    {"Category": [C(D, "month_name", "Mois")], "Y": [M("Total Flights", "Vols")], "Y2": [M("On-Time %"), M("Objectif ponctualité", "Objectif")]},
    {"categoryAxis": [props(showAxisTitle=False)],
     "valueAxis": [props(show=True, start=0.0, end=1000000.0, labelDisplayUnits=1000.0, gridlineShow=False, secShow=True, secStart=0.5, secEnd=0.9, secShowAxisTitle=False, showAxisTitle=False)],
     "legend": [props(show=True, position="Top")],
     "dataPoint": [props(defaultColor=PALE), props(ref("Total Flights"), fill=PALE), props(ref("On-Time %"), fill=NAVY), props(ref("Objectif ponctualité"), fill="#8C8C8C")],
     "lineStyles": [props(strokeWidth=3, showMarker=True, lineChartType="linear"), props(ref("Objectif ponctualité"), lineStyle="dashed", strokeWidth=2, showMarker=False)],
     "labels": [props(show=True, showAll=True), props(ref("Total Flights"), showSeries=False),
                props(ref("On-Time %"), showSeries=True, labelPosition="Above", color=NAVY), props(ref("Objectif ponctualité"), showSeries=False)]},
    head("Vols et ponctualité par mois", "colonnes = vols opérés · ligne = ponctualité · pointillés = objectif"), sort=(fld("Column", D, "month_name"), "Ascending")))
# --- map
avg = lambda t, c, n: {"field": {"Aggregation": {"Expression": fld("Column", t, c), "Function": 1}}, "queryRef": f"Avg({t}.{c})", "nativeQueryRef": n, "displayName": n}
png = "us_basemap.png"  # made by build_basemap.py; covers exactly the axis ranges below
img = {"image": {"name": lit(png), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": png}}}, "scaling": lit("Fill")}}
items.append(visual("v2general0map000000", "scatterChart", (844, 140, 640, 450), 3100,
    {"Category": [C(AP, "airport_code", "Aéroport")], "X": [avg(AP, "longitude", "Longitude")], "Y": [avg(AP, "latitude", "Latitude")],
     "Size": [M("Total Flights", "Vols")], "Tooltips": [M("On-Time %"), M("Avg Departure Delay")]},
    {"dataPoint": [props({"data": [{"dataViewWildcard": {"matchingOption": 1}}]}, fill=color(mexpr("Couleur ponctualité")))],
     "categoryAxis": [props(show=False, showAxisTitle=False, start=-126.0, end=-66.0, gridlineShow=False)],
     "valueAxis": [props(show=False, showAxisTitle=False, start=24.0, end=50.0, gridlineShow=False)],
     "plotArea": [{"properties": {"image": img, "transparency": lit(0.0)}}],
     "bubbles": [props(bubbleSize=-15.0)], "categoryLabels": [props(show=False)], "legend": [props(show=False)], "fillPoint": [props(show=True)]},
    head("Aéroports : trafic et ponctualité (États-Unis continentaux)", "taille = vols · marine ≥ 85 % · bleu 80-85 % · rose 75-80 % · rouge < 75 %", **AIRPORT_TIP)))
rp = os.path.join(ROOT, "..", "report.json"); r = json.load(open(rp, encoding="utf-8-sig"))
reg = next(x for x in r["resourcePackages"] if x["name"] == "RegisteredResources")["items"]
if not any(x["name"] == png for x in reg): reg.append({"name": png, "path": png, "type": "Image"})
json.dump(r, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# --- airline bars
items.append(visual("v2general0airline00", "barChart", (184, 610, 640, 450), 3200,
    {"Category": [C(AL, "airline_name", "Compagnie")], "Y": [M("Avg Arrival Delay")]},
    {"categoryAxis": [props(showAxisTitle=False, maxMarginFactor=45)], "valueAxis": [props(show=False, showAxisTitle=False, gridlineShow=False)],
     "dataPoint": [props(fill=RED), props(defaultColor=RED)], "labels": [props(show=True)]},
    head("Retard moyen à l'arrivée par compagnie", "en minutes"), sort=(fld("Measure", F, "Avg Arrival Delay"), "Descending")))
# --- funnel
items.append(visual("v2general0funnel000", "funnel", (844, 610, 640, 450), 3300,
    {"Y": [M("Vols programmés", "Programmés"), M("Total Flights", "Opérés"), M("Vols non déroutés", "Non déroutés"), M("Vols à l'heure", "À l'heure")]},
    {"dataPoint": [props(ref("Vols programmés"), fill="#8FA9C4"), props(ref("Total Flights"), fill="#6F93B8"), props(ref("Vols non déroutés"), fill="#476C94"), props(ref("Vols à l'heure"), fill=NAVY)],
     "labels": [props(show=True, funnelLabelStyle="Data, percent of first", labelDisplayUnits=1.0, percentageLabelPrecision=1, fontSize=10.0)]},
    head("Des vols programmés aux vols à l'heure", "nombre de vols et % des vols programmés")))
# --- gauge
items.append(visual("v2general0gauge0000", "gauge", (1504, 140, 394, 450), 3400,
    {"Y": [M("On-Time %")], "TargetValue": [M("Objectif ponctualité", "Objectif")]},
    {"axis": [props(min=0.5, max=1.0)], "dataPoint": [props(fill=NAVY, target=color(RED))], "calloutValue": [props(show=True, color=NAVY)], "target": [props(show=True)]},
    head("Ponctualité et objectif de 80 %", "% des vols programmés · échelle 50-100 %")))
# --- donut: native centre value bound to a short text measure
p = os.path.join(ROOT, P, "visuals", "81861b4d40db7cd38f40", "visual.json"); d = json.load(open(p, encoding="utf-8-sig"))
d["position"].update(x=1504, y=610, width=394, height=450)
d["visual"]["visualContainerObjects"]["padding"] = [props(top=13.0, left=15.0, right=15.0, bottom=52.0)]
d["visual"]["objects"]["legend"] = [props(show=False)]  # native legend truncates names; replaced by the two-line text below
d["visual"]["objects"]["labels"] = [props(position="outside", labelStyle="Percent of total", percentageLabelPrecision=1)]
d["visual"]["objects"]["centerValue"] = [props(show=False)]
d["visual"]["visualContainerObjects"].update(title=[props(text="Causes de retard")], subTitle=[props(text="part du total des minutes de retard")])
d["visual"]["query"]["queryState"]["Y"]["projections"] = [M("Total Delay Minutes")]
d["visual"]["query"]["queryState"]["Category"]["projections"] = [C(CA, "Cause groupée", "Cause")]
d["visual"]["objects"]["dataPoint"] = cause_fills()
d["visual"]["objects"]["slices"] = [props(innerRadiusRatio=70)]
items.append(d)
items.append(visual("v2general0donutcenter", "cardVisual", (1631, 824, 140, 42), 14500, {"Data": [M("Libellé minutes retard", "Total")]},
    {"value": [props({"id": "default"}, horizontalAlignment="center", fontSize=14.0, bold=True, fontColor=NAVY)], "label": [props({"id": "default"}, show=False)],
     "outline": [props({"id": "default"}, show=False)], "fillCustom": CLEAR, "cardCalloutArea": CAREA,
     "layout": [props(style="Cards", cellPadding=0, backgroundShow=False)]}, bare()))
leg = [list(CAUSES.items())[:2], list(CAUSES.items())[2:]]
para = lambda row: {"horizontalTextAlignment": "center", "textRuns": [r for n, c in row for r in (
    {"value": "● ", "textStyle": {"fontSize": "10pt", "color": c}}, {"value": n + "    ", "textStyle": {"fontFamily": "Segoe UI", "fontSize": "9pt", "color": "#263B59"}})]}
items.append(visual("v2general0donutlegend", "textbox", (1508, 1002, 386, 52), 14600, objects={"general": [{"properties": {"paragraphs": [para(r) for r in leg]}}]}, container=bare()))
OLD = ["v2general0insights0", "7433ffaf9117fac617bf", "850235ad58f6060b6754", "8b4b2d6f4ebaf86f5fde", "a2789f0aa9496456d4b6", "0956b7effdab618673b8",
       "d7d120c5bb27a90f5fa8", "e180bccf7fe94c61b434", "f7be4ecb5d154f57e51b", "dc87fa79af16e1cccfd3", "39ff6168df43509729f2"]
write(P, items, OLD); print("General:", len(items), "visuals written")

# --- the Month slicer must not flatten the 12-month sparklines
pj = os.path.join(ROOT, P, "page.json"); g = json.load(open(pj, encoding="utf-8-sig"))
g["visualInteractions"] = [{"source": "51b7c766c691d3d4d447", "target": f"v2general0kpi{i}line000", "type": "NoFilter"} for i in range(4)]
json.dump(g, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
