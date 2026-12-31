"""Page Annulations, v2: which reasons, when, who, where. One visual type per question, one screen."""
from pbir import *
P = "ee6c0b7e6b6b0390e648"; noax = dict(showAxisTitle=False)
N, RATE = "Cancelled Flights", "Taux d'annulation par motif"
reason = lambda: C(CR, "Motif", "Motif")
fills = cause_fills(CR, "Motif", REASONS); legend = [props(show=True, position="Top")]
share = lambda: [M("Part du motif", "Part des annulations")]
totals = lambda **k: [props(show=True, color=NAVY, bold=True, fontSize=10.0, **k)]
avg = lambda c, n: {"field": {"Aggregation": {"Expression": fld("Column", AP, c), "Function": 1}}, "queryRef": f"Avg({AP}.{c})", "nativeQueryRef": n, "displayName": n}
png = "us_basemap.png"  # registered by build_general.py; covers exactly the axis ranges below
img = {"image": {"name": lit(png), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": png}}}, "scaling": lit("Fill")}}
items = [
    visual("v2canc00reasons00000", "donutChart", (184, 140, 420, 450), 1000, {"Category": [reason()], "Y": [M("Part du motif (anneau)", "Part des annulations")], "Tooltips": [M(N), M("Texte Sécurité", "Autre motif : Sécurité")]},
        {"dataPoint": fills, "legend": [props(show=True, position="Bottom")], "slices": [props(innerRadiusRatio=60)], "centerValue": [props(show=False)],
         # the measure format is blank under 0.5%: no label for Sécurité, whose figures are in the tooltip of every slice
         "labels": [props(position="outside", labelStyle="Data", labelDisplayUnits=1.0, fontSize=10.0)]},
        head("Quels motifs ?", "part de chaque motif dans les vols annulés"), sort=(fld("Measure", F, "Part du motif (anneau)"), "Descending")),
    visual("v2canc00months000000", "columnChart", (624, 140, 1274, 450), 1100, {"Category": [C(D, "month_name", "Mois")], "Series": [reason()], "Y": [M(N)], "Tooltips": share()},
        {"dataPoint": fills, "legend": legend, "categoryAxis": [props(show=True, innerPadding=30.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, **noax)],
         "labels": [props(show=False)], "totals": totals(labelDisplayUnits=1.0)},
        head("Quand dans l'année ? Vols annulés par mois", "hauteur = vols annulés · couleurs = motifs"), sort=(fld("Column", D, "month_name"), "Ascending")),
    visual("v2canc00airlines0000", "barChart", (184, 610, 560, 450), 1300, {"Category": [C(AL, "airline_name", "Compagnie")], "Series": [reason()], "Y": [M(RATE, "Taux d'annulation")], "Tooltips": share() + [M(N)]},
        {"dataPoint": fills, "legend": legend, "categoryAxis": [props(show=True, maxMarginFactor=40, innerPadding=20.0, preferredCategoryWidth=20.0, fontSize=9.0, **noax)],
         "valueAxis": [props(show=False, gridlineShow=False, **noax)], "labels": [props(show=False)], "totals": totals(labelPrecision=1)},
        head("Qui ? Taux d'annulation par compagnie", "longueur = % des vols programmés · couleurs = motifs"), sort=(fld("Measure", F, RATE), "Descending")),
    visual("v2canc00map000000000", "scatterChart", (764, 610, 560, 450), 1400,
        {"Category": [C(AP, "airport_code", "Aéroport")], "X": [avg("longitude", "Longitude")], "Y": [avg("latitude", "Latitude")], "Size": [M(N)], "Tooltips": [M("Cancel Rate %"), M("Texte motif principal", "Motif principal")]},
        {"dataPoint": [props({"data": [{"dataViewWildcard": {"matchingOption": 1}}]}, fill=color(mexpr("Couleur annulations aéroport")))],
         "categoryAxis": [props(show=False, showAxisTitle=False, start=-126.0, end=-66.0, gridlineShow=False)], "valueAxis": [props(show=False, showAxisTitle=False, start=24.0, end=50.0, gridlineShow=False)],
         "plotArea": [{"properties": {"image": img, "transparency": lit(0.0)}}], "bubbles": [props(bubbleSize=-19.0)], "categoryLabels": [props(show=False)], "legend": [props(show=False)], "fillPoint": [props(show=True)]},
        head("Où ? Vols annulés par aéroport d'origine", mexpr("Sous-titre carte annulations"), **AIRPORT_TIP)),
    visual("v2canc00weekday00000", "columnChart", (1344, 610, 554, 450), 1500, {"Category": [C(D, "day_name", "Jour")], "Y": [M(N)], "Tooltips": [M("Cancel Rate %")]},
        {"dataPoint": [props(fill=NAVY), props(defaultColor=NAVY)], "legend": [props(show=False)], "categoryAxis": [props(show=True, innerPadding=25.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, start=0.0, **noax)],
         "labels": [props(show=True, labelPosition="OutsideEnd", labelDisplayUnits=1.0, color=NAVY, bold=True, fontSize=10.0)]},
        head("Quels jours ? Vols annulés par jour de la semaine"), sort=(fld("Column", D, "day_name"), "Ascending")),
]
D0 = {"id": "default"}  # full number in the centre of the donut
items.append(visual("v2canc00donutcenter0", "cardVisual", (324, 361, 140, 42), 1050, {"Data": [M(N)]},
    {"value": [props(D0, horizontalAlignment="center", fontSize=16.0, bold=True, fontColor=NAVY, labelDisplayUnits=1.0)], "label": [props(D0, show=False)], "outline": [props(D0, show=False)],
     "fillCustom": [props(D0, show=True, fillColor="#FFFFFF", transparency=100.0)], "cardCalloutArea": [props(D0, show=True, backgroundFillColor="#FFFFFF", backgroundTransparency=100.0)],
     "layout": [props(style="Cards", cellPadding=0, backgroundShow=False)]}, bare()))
items += rail(P, "370ae99f3c483889db25", 744)
p = os.path.join(ROOT, P, "visuals", "370ae99f3c483889db25", "visual.json"); v = json.load(open(p, encoding="utf-8-sig")); o = v["visual"]["objects"]
o["value"] = [x for x in o["value"] if x.get("selector", {}).get("metadata") != ref(N)] + [props(ref(N), labelDisplayUnits=1.0)]  # 89 884, not 90K
json.dump(v, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
write(P, items, ["v2canc00insights0000", "v2canc00daily0000000", "2d7d3db5f6af5f09d18d", "471f766e902aa655fc1c", "865a98212414af7c5199", "943ab543ce73cf52abbe", "b120f625d523076755a2", "dd27bd5da4f5a94efb2a", "f8e9a8c9aa7c0b1fca59"])  # v1
print("Annulations:", len(items), "visuals written")
