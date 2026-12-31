"""French page names, banners and slicers of every page."""
import glob
from pbir import *
PAGES = {"044ee720485ca587e446": ("Général", "Vue générale"), "18392ff5ea6b644a8d1b": ("Compagnies", "Performance · Compagnies"), "d1a605c0b3f24789a0e1": ("Diagnostic", "Performance · Diagnostic"), "c809540fa04fe617321a": ("Retards", "Retards"), "ee6c0b7e6b6b0390e648": ("Annulations", "Annulations"), ROUTES: ("Routes", "Routes"), RISKP: ("Risque de retard", "Risque de retard")}
load = lambda p: json.load(open(p, encoding="utf-8-sig"))
def save(o, p): json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for page, (tab, banner) in PAGES.items():
    p = os.path.join(ROOT, page, "page.json"); g = load(p); g["displayName"] = tab; save(g, p)
    for p in glob.glob(os.path.join(ROOT, page, "visuals", "*", "visual.json")):
        o = load(p); v = o["visual"]
        if v["visualType"] == "slicer":
            x = v["query"]["queryState"]["Values"]["projections"][0]; x["displayName"] = {"airline_name": "Compagnie", "month_name": "Mois"}[x["nativeQueryRef"]]
            v["visualContainerObjects"]["title"][0]["properties"]["text"] = lit(x["displayName"])
            hd = v.setdefault("objects", {}).setdefault("header", [{"properties": {}}]); hd[0]["properties"]["text"] = lit(x["displayName"]); save(o, p)
        elif v["visualType"] == "textbox" and o["position"]["y"] == 40:
            v["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["value"] = f"Vols USA 2015 · {banner}"
            v["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["textStyle"]["fontSize"] = "32pt"; o["position"].update(y=40, width=936); save(o, p)
        elif v["visualType"] == "pageNavigator":  # one button per visible page; wide enough for six
            o["position"].update(x=1040, width=840); save(o, p)
print("French names set on", len(PAGES), "pages")
