"""Pages Compagnies (who is on time?) and Diagnostic (why and when are flights late?), one 16:9 screen each."""
import json, os
from pbir import *
P, DIAG = "18392ff5ea6b644a8d1b", "d1a605c0b3f24789a0e1"; HEIGHT = 1080
TOP, LOW, H = 140, 610, 450  # two rows
AD, DT = "flights_dw dim_airport_dest", "flights_dw dim_time"
base = os.path.join(ROOT, P)
TREE_AIRPORT = "ORD"  # branch opened by default
items = []
noax = dict(showAxisTitle=False)
first = lambda t, c, n: {"field": {"Aggregation": {"Expression": fld("Column", t, c), "Function": 3}}, "queryRef": f"Min({t}.{c})", "nativeQueryRef": n, "displayName": n}
# the "Inconnu" airline has key 0 in dim_airline (not -1)
known = [{"name": "v2perfknownairline00", "field": fld("Column", AL, "airline_key"), "type": "Advanced",
          "filter": {"Version": 2, "From": [{"Name": "d", "Entity": AL, "Type": 0}],
                     "Where": [{"Condition": {"Not": {"Expression": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "airline_key"}}, "Right": {"Literal": {"Value": "0L"}}}}}}}]}}]
# Compagnies, row 1: small multiples + animated scatter
items.append(visual("v2perf000multiples00", "lineChart", (184, TOP, 1000, H), 1000,
    {"Category": [C(D, "month", "Mois")], "Y": [M("On-Time %"), M("Objectif ponctualité", "Objectif 80 %")], "Rows": [C(AL, "airline_name", "Compagnie")]},
    {"smallMultiplesLayout": [props(layoutType="custom", rowCount=3, columnCount=5, gridLineShow=False)], "subheader": [props(show=True, fontSize=9.0, bold=True, fontColor=NAVY)],
     "categoryAxis": [props(show=True, axisType="Scalar", start=1.0, end=12.0, fontSize=8.0, **noax)],
     "valueAxis": [props(show=True, start=0.4, end=1.0, fontSize=8.0, **noax)], "legend": [props(show=True, position="Top")],
     "dataPoint": [props(ref("On-Time %"), fill=NAVY), props(ref("Objectif ponctualité"), fill="#8C8C8C")],
     "lineStyles": [props(strokeWidth=2, showMarker=False, lineChartType="linear"), props(ref("Objectif ponctualité"), lineStyle="dashed", strokeWidth=1)]},
    head("Ponctualité mensuelle par compagnie", "mois 1 à 12, même échelle (40-100 %) · US Airways s'arrête en juin (fusion avec American)"), sort=(fld("Column", AL, "airline_name"), "Ascending"), filters=known))
items.append(visual("v2perf000playscatter", "scatterChart", (1204, TOP, 694, H), 1100,
    {"Category": [C(AL, "airline_code", "Code")], "Tooltips": [first(AL, "airline_name", "Compagnie"), M("On-Time %")], "X": [M("Avg Departure Delay")], "Y": [M("Avg Arrival Delay")], "Size": [M("Total Flights", "Vols")], "Play": [C(D, "month_name", "Mois")]},
    {"dataPoint": [props(fill=NAVY), props(defaultColor=NAVY)], "categoryLabels": [props(show=True, fontSize=10.0, color=NAVY)], "bubbles": [props(bubbleSize=0)], "legend": [props(show=False)],
     "categoryAxis": [props(show=True, showAxisTitle=True, titleText="Retard moyen au départ (min)", start=-3.0, end=37.0)],
     "valueAxis": [props(show=True, showAxisTitle=True, titleText="Retard moyen à l'arrivée (min)", start=-6.0, end=37.0)]},
    head("Compagnies : retard au départ et à l'arrivée", "taille = vols · lecture = mois par mois · codes : voir le tableau")))
# Diagnostic, row 2: decomposition tree + risk index
items.append(visual("v2perf000decomptree0", "decompositionTreeVisual", (184, LOW, 930, H), 1200,
    {"Analyze": [M("Delay Rate %")], "ExplainBy": [C(AL, "airline_name", "Compagnie"), C(AP, "airport_code", "Aéroport"), C(DT, "hour", "Heure")]},
    {"dataBars": [props(dataBarColor=RED, positiveBarColor=RED, dataBarBackgroundColor="#EDF1F5", dataBarScalingType="levelMaximum")], "tree": [props(accentColor=NAVY, density="dense", effectiveBarsPerLevel=4)]},
    head("Décomposition du taux de retard", "compagnie → aéroport d'origine → heure prévue · cliquez sur un nœud pour changer de branche"), sort=(fld("Measure", F, "Delay Rate %"), "Descending")))
L = lambda v: [{"Literal": {"Value": v}}]
lev = lambda t, c: {"queryRefs": [f"{t}.{c}"], "isCollapsed": True, "identityKeys": [fld("Column", t, c)], "isPinned": True}
items[-1]["visual"]["expansionStates"] = [{"roles": ["ExplainBy"], "levels": [lev(AL, "airline_name"), lev(AP, "airport_code"), lev(DT, "hour")],
    "root": {"isToggled": True, "children": [{"identityValues": L("'Spirit Air Lines'"), "isToggled": True, "children": [{"identityValues": L(f"'{TREE_AIRPORT}'"), "isToggled": True}]}]}}]
# Risk index: the 10 worst segments (standard visual: key influencers do not work with "Publish to web")
FA = "Facteurs de risque"
srcf = lambda k, a, c: {k: {"Expression": {"SourceRef": {"Source": a}}, "Property": c}}
worst = [{"name": "v2diagworstsegments0", "field": fld("Column", FA, "Segment"), "type": "TopN",
          "filter": {"Version": 2, "From": [
              {"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {"Version": 2, "From": [{"Name": "z", "Entity": FA, "Type": 0}, {"Name": "f", "Entity": F, "Type": 0}],
                  "Select": [{**srcf("Column", "z", "Segment"), "Name": "field"}], "OrderBy": [{"Direction": 2, "Expression": srcf("Measure", "f", "Indice de risque")}], "Top": 10}}}},
              {"Name": "z", "Entity": FA, "Type": 0}],
              "Where": [{"Condition": {"In": {"Expressions": [srcf("Column", "z", "Segment")], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}]
items.append(visual("v2diag000riskindex00", "columnChart", (1134, LOW, 764, H), 1300,
    {"Category": [C(FA, "Segment")], "Y": [M("Indice de risque")]},
    {"categoryAxis": [props(show=True, innerPadding=25.0, fontSize=9.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, start=0.0, **noax)],
     "labels": [props(show=True, fontSize=10.0, bold=True, labelPrecision=2, labelPosition="OutsideEnd", color=NAVY)],
     "dataPoint": [props(fill=RED), {"properties": {"fill": color(mexpr("Couleur indice de risque"))}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
     "y1AxisReferenceLine": [props({"id": "1"}, show=True, displayName="moyenne", value=1.0, lineColor=NAVY, style="dashed", transparency=0.0, position="front",
                                   dataLabelShow=True, dataLabelText="Name", dataLabelColor=NAVY, dataLabelHorizontalPosition="right", dataLabelBackgroundShow=True, dataLabelBackgroundColor="#FFFFFF", dataLabelBackgroundTransparency=0.0, dataLabelVerticalPosition="under")]},
    head("Quels facteurs augmentent le risque de retard ?", "1,5 = 50 % de risque en plus que la moyenne"), sort=(fld("Measure", F, "Indice de risque"), "Descending"), filters=worst))
# Histogram (Diagnostic), treemap (Compagnies)
tr = lambda v: {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": fld("Column", F, "Tranche retard"), "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}
every = lambda m=None: {"data": [{"dataViewWildcard": {"matchingOption": 1}}], **({"metadata": m} if m else {})}
def gradient(measure, lo, hi, bounds=None):  # bounds: fixed scale, still right when one row is left
    val = lambda i: {"value": {"Literal": {"Value": f"{bounds[i]}D"}}} if bounds else {}
    return color({"expr": {"FillRule": {"Input": fld("Measure", F, measure), "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": f"'{lo}'"}}, **val(0)}, "max": {"color": {"Literal": {"Value": f"'{hi}'"}}, **val(1)}, "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}})
items.append(visual("v2perf000histogram00", "columnChart", (184, TOP, 520, H), 1400,
    {"Category": [C(F, "Tranche retard", "Retard à l'arrivée")], "Y": [M("Total Flights", "Vols")]},
    {"categoryAxis": [props(innerPadding=5.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, **noax)], "labels": [props(show=True, labelDisplayUnits=1.0)],
     "dataPoint": [props(defaultColor=NAVY)] + [props(tr(k), fill=c) for k, c in (("En avance", NAVY), ("0-15 min", "#6F93B8"), ("15-30 min", "#E6A3A3"), ("30-60 min", "#D65C5C"), ("60+ min", RED), ("Dérouté", "#A6A6A6"))]},
    head("Vols par tranche de retard à l'arrivée", "rouge = 15 min ou plus · gris = dérouté"), sort=(fld("Column", F, "Tranche retard"), "Ascending")))
items.append(visual("v2perf000treemap0000", "treemap", (1064, LOW, 834, H), 1500,
    {"Group": [C(AL, "airline_name", "Compagnie")], "Values": [M("Part des vols", "Part des vols")], "Tooltips": [M("Total Flights", "Vols")]},
    {"dataPoint": [props(every(), fill=gradient("Part des vols", "#7FA0C2", NAVY))], "legend": [props(show=False)],
     "categoryLabels": [props(show=True, color="#FFFFFF", fontSize=10.0)], "labels": [props(show=True, color="#FFFFFF", fontSize=10.0)]},
    head("Part des vols par compagnie", "surface = % des vols opérés"), sort=(fld("Measure", F, "Part des vols"), "Descending")))
# Airline table (Compagnies), delay by hour and airport table (Diagnostic)
def bars(m, c): return {"properties": {"dataBars": {"positiveColor": color(c), "negativeColor": color("#6F93B8"), "axisColor": color("#C8C8C8"), "reverseDirection": lit(False), "hideText": lit(False)}}, "selector": {"metadata": ref(m)}}
icon = {"properties": {"icon": {"kind": "Icon", "layout": lit("Before"), "verticalAlignment": lit("Middle"), "value": mexpr("Icône ponctualité")}}, "selector": every(ref("On-Time %"))}
SPK = f"SparklineData({F}.On-Time %_[{D}.month])"
spark = {"field": {"SparklineData": {"Measure": fld("Measure", F, "On-Time %"), "Groupings": [fld("Column", D, "month")]}}, "queryRef": SPK, "nativeQueryRef": "Tendance mensuelle", "displayName": "Tendance mensuelle"}
look = {"grid": [props(rowPadding=2, gridVertical=False, textSize=9.0)], "columnHeaders": [props(bold=True, fontColor=NAVY, fontSize=9.0, wordWrap=True, columnAdjustment="growToFit")]}
items.append(visual("v2perf000airlinetab0", "tableEx", (184, LOW, 860, H), 1800,
    {"Values": [C(AL, "airline_code", "Code"), C(AL, "airline_name", "Compagnie"), M("Total Flights", "Vols"), M("On-Time %"), M("Avg Arrival Delay", "Retard arrivée (min)"), spark]},
    {**look, "values": [props(fontSize=9.0), icon, props(every(ref("Avg Arrival Delay")), backColor=gradient("Avg Arrival Delay", "#FFFFFF", "#E88C8C", (0, 15)))],
     "columnFormatting": [bars("Total Flights", PALE)], "sparklines": [props(SPK, chartType="line", dataColor=NAVY, strokeWidth=2)], "total": [props(totals=True)]},
    head("Bilan des compagnies", "ponctualité BTS : vert ≥ 80 % · orange 75-80 % · rouge < 75 %"), sort=(fld("Measure", F, "On-Time %"), "Descending"), filters=known))
items.append(visual("v2perf000hourcombo00", "areaChart", (724, TOP, 600, H), 1900,
    {"Category": [C(DT, "hour", "Heure")], "Y": [M("Avg Departure Delay", "Retard moyen au départ (min)")], "Y2": [M("On-Time %")]},
    {"categoryAxis": [props(show=True, axisType="Scalar", start=0.0, end=23.0, **noax)],
     "valueAxis": [props(show=True, start=0.0, end=20.0, **noax)], "legend": [props(show=True, position="Top")],
     "dataPoint": [props(ref("Avg Departure Delay"), fill=RED), props(ref("On-Time %"), fill=NAVY)],
     "lineStyles": [props(strokeWidth=2, showMarker=False, lineChartType="linear"), props(ref("Avg Departure Delay"), areaShow=True), props(ref("On-Time %"), areaShow=False, strokeWidth=3)]},
    head("Retard et ponctualité selon l'heure prévue", "aire rouge = minutes (gauche) · ligne marine = ponctualité")))
# the 50 busiest airports of the current selection (a fixed number of flights would empty the table under a filter)
src = lambda k, a, c: {k: {"Expression": {"SourceRef": {"Source": a}}, "Property": c}}
big = [{"name": "v2perfbigairports000", "field": fld("Column", AP, "airport_code"), "type": "TopN",
        "filter": {"Version": 2, "From": [
            {"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {"Version": 2, "From": [{"Name": "a", "Entity": AP, "Type": 0}, {"Name": "f", "Entity": F, "Type": 0}],
                "Select": [{**src("Column", "a", "airport_code"), "Name": "field"}], "OrderBy": [{"Direction": 2, "Expression": src("Measure", "f", "Total Flights")}], "Top": 50}}}},
            {"Name": "a", "Entity": AP, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [src("Column", "a", "airport_code")], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}]
items.append(visual("v2perf000airporttab0", "tableEx", (1344, TOP, 554, H), 2000,
    {"Values": [C(AP, "airport_code", "Aéroport"), M("Total Flights", "Vols"), M("On-Time %"), M("Avg Taxi Out", "Roulage départ (min)"), M("Avg Taxi In (Arrivals)", "Roulage arrivée (min)")]},
    {**look, "values": [props(fontSize=9.0), props(every(ref("On-Time %")), backColor=gradient("On-Time %", "#E88C8C", "#FFFFFF"))],
     "columnFormatting": [bars("Total Flights", PALE), bars("Avg Taxi Out", "#E6A3A3"), bars("Avg Taxi In (Arrivals)", "#9DB8D3")], "total": [props(totals=False)]},
    head("Aéroports : ponctualité, roulage", "les 50 plus fréquentés, pires d'abord"), sort=(fld("Measure", F, "On-Time %"), "Ascending"), filters=big))
# KPI rail: the same five cards on both pages, diverted flights in full (15 187)
KPI = ["On-Time %", "Delay Rate %", "Avg Departure Delay", "Avg Arrival Delay", "Diverted Flights"]
def dump(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
cp = os.path.join(base, "visuals", "4c8c858d2d359debf002", "visual.json"); cv = json.load(open(cp, encoding="utf-8-sig")); q = cv["visual"]
have = {d["nativeQueryRef"]: d for d in q["query"]["queryState"]["Data"]["projections"]}
q["query"]["queryState"]["Data"]["projections"] = [have[k] for k in KPI]
q["objects"]["value"] = [o for o in q["objects"].get("value", []) if o.get("selector", {}).get("metadata") != ref("Diverted Flights")] + [props(ref("Diverted Flights"), labelDisplayUnits=1.0)]
dump(cv, cp); rail(P, "4c8c858d2d359debf002", 744)
# Split: these five visuals answer "why and when"
moved = ["v2perf000histogram00", "v2perf000hourcombo00", "v2perf000airporttab0", "v2perf000decomptree0", "v2diag000riskindex00"]
diag = [v for v in items if v["name"] in moved]; items = [v for v in items if v["name"] not in moved]
for v in diag: v["name"] = v["name"].replace("v2perf", "v2diag")
write(P, items, moved + ["v2perf000influencers"] + ["v218392fkpisub000000", "v218392fkpisub000001"])
# Diagnostic takes its banner, navigation, slicers (same sync groups) and KPI rail from Compagnies
CHROME = {"083f53427dd4d89ee6e3": "v2diag000banner00000", "0c99fb2c3bbf2a5db4a1": "v2diag000navigator00", "a0d3cfcce25e016e4c86": "v2diag000bannerback0",
          "b5ebe7f354a9c0921d53": "v2diag000slicerairl0", "79d035441cb2d953b532": "v2diag000slicermonth", "4c8c858d2d359debf002": "v2diag000kpirail0000"}
for old, new in CHROME.items():
    v = json.load(open(os.path.join(base, "visuals", old, "visual.json"), encoding="utf-8-sig")); v["name"] = new; diag.append(v)
write(DIAG, diag, ["v2diag000influencers"])
g = json.load(open(os.path.join(base, "page.json"), encoding="utf-8-sig")); g.update(displayOption="FitToPage", height=HEIGHT); dump(g, os.path.join(base, "page.json"))
dump({**g, "name": DIAG, "displayName": "Diagnostic"}, os.path.join(ROOT, DIAG, "page.json"))
pp = os.path.join(ROOT, "pages.json"); o = json.load(open(pp, encoding="utf-8-sig"))
if DIAG not in o["pageOrder"]: o["pageOrder"].insert(o["pageOrder"].index(P) + 1, DIAG); dump(o, pp)
print("Compagnies:", len(items), "visuals, Diagnostic:", len(diag))
