"""Page Delay, v2: which causes, when, who. Fits one screen."""
import json, os
from pbir import *
P = "c809540fa04fe617321a"; HEIGHT = 1080
DT, CAS = "flights_dw dim_time", "Cascade causes"; noax = dict(showAxisTitle=False)
cause, minutes = (lambda: C(CA, "Cause groupée", "Cause")), (lambda: M("Total Delay Minutes", "Minutes de retard"))
legend = [props(show=True, position="Top")]
every = lambda m: {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref(m)}
T, B = "Total Delay Minutes", "Cascade base"
MPF = "Delay Minutes per Flight"
per_flight = lambda: {"Series": [cause()], "Y": [M(MPF, "Minutes par vol")], "Tooltips": [M("Part de la cause", "Part du retard")]}
# totals only: the split by cause stays in the tooltip
stacked = {"dataPoint": cause_fills(), "legend": legend, "valueAxis": [props(show=False, gridlineShow=False, **noax)], "labels": [props(show=False)],
           "totals": [props(show=True, color=NAVY, bold=True, fontSize=10.0, labelPrecision=1)]}
STEPS = {**CAUSES, "Total": "#0F1F36"}
items = [
    # the native waterfall has no colour per bar: stacked columns on an invisible base
    visual("v2delay0cascade00000", "columnChart", (184, 140, 560, 450), 1000, {"Category": [C(CAS, "Étape", "Cause")], "Y": [M(B, "Début")] + [M(f"Cascade {k}", k) for k in STEPS]},
        {"dataPoint": [props(ref(B), fill="#FFFFFF", fillTransparency=100.0)] + [props(ref(f"Cascade {k}"), fill=c) for k, c in STEPS.items()],
         "legend": [props(show=False)], "categoryAxis": [props(show=True, innerPadding=15.0, **noax)], "valueAxis": [props(show=False, gridlineShow=False, **noax)],
         "labels": [props(show=True, showAll=True, color="#FFFFFF", bold=True, fontSize=10.0, labelDisplayUnits=0.0, labelPrecision=1, labelOverflow=True, optimizeLabelDisplay=False), props(ref(B), showSeries=False)]
             + [props(ref(f"Cascade {k}"), showSeries=True, color="#1A1A1A" if k == "Autres" else "#FFFFFF", **({"fontSize": 8.0} if k == "Autres" else {})) for k in STEPS]},
        head("Quelles causes ? Minutes de retard par cause", "chaque cause s'ajoute au total · Autres = Météo + Sécurité"), sort=(fld("Column", CAS, "Étape"), "Ascending")),
    visual("v2delay0monthlines00", "lineChart", (764, 140, 1134, 450), 1100, {"Category": [C(D, "month_name", "Mois")], "Series": [cause()], "Y": [minutes()]},
        {"dataPoint": cause_fills(), "legend": legend, "categoryAxis": [props(show=True, **noax)], "valueAxis": [props(show=True, start=0.0, labelDisplayUnits=0.0, **noax)],
         "lineStyles": [props(strokeWidth=3, showMarker=True, lineChartType="linear")]},
        head("Quand dans l'année ? Minutes de retard par mois", "une courbe par cause"), sort=(fld("Column", D, "month_name"), "Ascending")),
    visual("v2delay0whoairline00", "barChart", (184, 610, 840, 450), 1300, {"Category": [C(AL, "airline_name", "Compagnie")], **per_flight()},
        {**stacked, "categoryAxis": [props(show=True, maxMarginFactor=35, innerPadding=20.0, preferredCategoryWidth=20.0, fontSize=9.0, **noax)]},
        head("Qui ? Minutes de retard par vol et par compagnie", "longueur = retard moyen par vol · couleurs = causes"), sort=(fld("Measure", F, MPF), "Descending")),
    visual("v2delay0whenperiod00", "columnChart", (1044, 610, 854, 450), 1500, {"Category": [C(DT, "period", "Moment")], **per_flight()},
        {**stacked, "categoryAxis": [props(show=True, innerPadding=35.0, fontSize=10.0, **noax)]},
        head("Quand dans la journée ? Minutes de retard par vol selon le moment", "le retard dû à l'avion précédent augmente au fil de la journée (effet domino)"), sort=(fld("Column", DT, "period"), "Ascending")),
]
items += rail(P, "22e1b5fa0bc433a91933", 744, ["Taux de retard des vols arrivés"], {ref("Total Delay Minutes"): 1, ref("Delayed Flights"): 2})
write(P, items, ["v2delay0insights0000", "01c6461981c5338d2398", "0a8f1a5456cd2073870a", "19864ac3bd02c9f2e53f", "27508b238610c5c2d9d1", "2aac02793336e538244e", "37e91b726d596156a9a5", "b588040c29a823fb9787",  # v1
    "v2delay0airlineshare", "v2delay0heatmap00000", "v2delay0waterfall000", "v2delay0monthshare0", "v2delay0ribbon000000", "v2delay0arriveddr000"])
pj = os.path.join(ROOT, P, "page.json"); g = json.load(open(pj, encoding="utf-8-sig"))
g.update(displayOption="FitToPage", height=HEIGHT); json.dump(g, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("Delay:", len(items), "visuals written")
