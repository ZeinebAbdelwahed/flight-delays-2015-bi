"""Retards des vols USA 2015 : prédiction du risque et tableau de bord. Aucune connexion à MySQL."""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from prediction import PERIODS, Predictor

POWERBI_URL = "https://app.powerbi.com/view?r=eyJrIjoiNTYyNzBmOTQtZWQwYS00NDUzLThkMDctZWNiYTQ3ZjNiNTQ2IiwidCI6ImE2MmVlN2M0LWVkMmQtNDk5MS1iNGI4LTMxMjBlODMzM2UxMSJ9"
DATA = Path(__file__).resolve().parent / "data"
NAVY, RED, ORANGE, GREY, BLUE, TEXT = "#1F3A5F", "#C00000", "#E8742A", "#A6A6A6", "#4A90C2", "#263B59"
CAUSES = {"Avion en retard": NAVY, "Compagnie": RED, "Système aérien": ORANGE, "Autres": GREY}
MOTIFS = {"Météo": BLUE, "Compagnie": RED, "Système aérien": ORANGE, "Sécurité": GREY}
RISK = {"Faible": NAVY, "Moyen": ORANGE, "Élevé": RED}
DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MONTHS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
SHORT = ["Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin", "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]

st.set_page_config(page_title="Vols USA 2015 : retards", page_icon="✈️", layout="wide")
st.markdown(f"""<style>
.block-container {{padding-top: 4rem; padding-bottom: 1rem; max-width: 1400px}}
.banner {{background: {NAVY}; color: #fff; border-radius: 10px; padding: 14px 24px; font-size: 1.6rem; margin-bottom: .4rem}}
.kpi {{background: #fff; border: 1px solid #E3E7ED; border-radius: 8px; padding: 10px; text-align: center; color: #5F6B7A; font-size: .9rem}}
.kpi b {{display: block; color: {NAVY}; font-size: 1.7rem; line-height: 1.3}}
.risk {{border-radius: 10px; padding: 18px; text-align: center; color: #fff; font-size: 1.05rem; margin-bottom: 14px}}
.risk b {{display: block; font-size: 2.6rem; line-height: 1.2}}
</style><div class="banner">Vols USA 2015 · Retards et risque de retard</div>""", unsafe_allow_html=True)

@st.cache_resource
def predictor(): return Predictor()

@st.cache_data
def load(name): return pd.read_parquet(DATA / f"{name}.parquet")

def nb(x, d=0): return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
def pct(x, d=1): return f"{nb(100 * x, d)} %"

def show(fig, title, subtitle, height=300, legend=False, **kw):
    fig.update_layout(title=dict(text=f"{title}<br><span style='font-size:12px;color:#5F6B7A'>{subtitle}</span>", font=dict(size=16, color=NAVY, weight="normal"), x=0.02, y=1 - 14 / height, yanchor="top"),
                      height=height, margin=dict(l=10, r=20, t=100 if legend else 78, b=10), paper_bgcolor="#fff", plot_bgcolor="#fff", font=dict(color=TEXT, size=13, family="Source Sans Pro, Segoe UI, sans-serif"), separators=", ",
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None, traceorder="normal"), showlegend=legend, **kw)
    fig.update_xaxes(showgrid=False, zeroline=False, automargin=True); fig.update_yaxes(showgrid=False, zeroline=False, automargin=True, ticks="outside", tickcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True, theme=None, config=dict(displayModeBar=False), key=title)

def prediction_tab():
    airlines, airports, hours, routes = load("compagnies").sort_values("nom"), load("aeroports").set_index("airport_key"), load("heures").set_index("heure")["moment"], load("routes")
    label = (airports["ville"] + ", " + airports["etat"] + " (" + airports["code"] + ")").to_dict()
    by_label = lambda keys: sorted(keys, key=label.get)
    form, result = st.columns([1.1, 1], gap="large")
    with form:
        st.markdown("##### Le vol")
        names = airlines.set_index("airline_key")["nom"].to_dict()
        a = st.selectbox("Compagnie", list(names), format_func=names.get, index=list(names).index(10), key="compagnie")
        r = routes[routes.airline_key == a]
        c1, c2 = st.columns(2)
        origins = by_label(r.origin_key.unique()); big = r.groupby("origin_key")["vols"].sum().idxmax()
        o = c1.selectbox("Aéroport d'origine", origins, format_func=label.get, index=origins.index(big), key=f"origine_{a}")
        ro = r[r.origin_key == o]; dests = by_label(ro.dest_key.unique()); top = ro.loc[ro.vols.idxmax(), "dest_key"]
        d = c2.selectbox("Aéroport de destination", dests, format_func=label.get, index=dests.index(top), key=f"destination_{a}_{o}")
        c1, c2 = st.columns(2)
        h = c1.selectbox("Heure de départ prévue", list(range(24)), index=17, format_func=lambda x: f"{x} h à {x} h 59", key="heure")
        j = c2.selectbox("Jour de la semaine", list(range(1, 8)), index=4, format_func=lambda x: DAYS[x - 1], key="jour")
        route = ro[ro.dest_key == d].iloc[0]
        c1, c2 = st.columns(2)
        c1.text_input("Distance (automatique)", f"{nb(route.distance * 1.609344)} km", disabled=True, key=f"distance_{a}_{o}_{d}")
        t = c2.number_input("Durée programmée (min)", 15, 800, int(route.duree), 5, key=f"duree_{a}_{o}_{d}", help="Remplie avec la durée habituelle de la compagnie sur cette route. Vous pouvez la modifier.")
        st.caption("Seules les destinations desservies par la compagnie en 2015 sont proposées.")
    flight = pd.DataFrame([dict(day_of_week=j, hour=h, period=PERIODS[hours[h]], airline_key=a, origin_key=o, dest_key=d, distance=int(route.distance), scheduled_time=t)])
    p, risk, x = predictor().predict(flight); p, risk, x = float(p[0]), str(risk[0]), x.iloc[0]; m = predictor().p
    low, high = 100 * m["seuil_moyen"], 100 * m["seuil_eleve"]
    with result:
        st.markdown("##### Le risque")
        st.markdown(f'<div class="risk" style="background:{RISK[risk]}">Probabilité d\'arriver avec 15 min de retard ou plus<b>{pct(p)}</b>Risque {risk.lower()}</div>', unsafe_allow_html=True)
        g = go.Figure(go.Bar(y=["Ce vol", "Heure de départ", "Aéroport d'origine", "Route"], x=[100 * v for v in (p, x.rate_hour, x.rate_origin, x.rate_route)], orientation="h",
                             marker_color=[RISK[risk]] + ["#B7C7D9"] * 3, text=[pct(v) for v in (p, x.rate_hour, x.rate_origin, x.rate_route)], textposition="inside", insidetextanchor="start", textangle=0, textfont=dict(color=["#fff"] + [TEXT] * 3, size=13),
                             hovertemplate="%{y} : %{text}<extra></extra>"))
        g.add_vline(x=100 * m["retard_moyen"], line_dash="dot", line_color="#7F7F7F", annotation_text=f"moyenne {pct(m['retard_moyen'])}", annotation_position="top")
        g.update_xaxes(range=[0, max(45, 115 * p)], ticksuffix=" %"); g.update_yaxes(autorange="reversed")
        show(g, "Ce vol face aux taux de retard habituels", "part des vols arrivés avec 15 min de retard ou plus, janvier à septembre 2015", 290)
        st.caption(f"Classes : Faible < {nb(low, 1)} % · Moyen {nb(low, 1)} à {nb(high)} % · Élevé ≥ {nb(high)} %. Modèle LightGBM {m['version']}. "
                   "C'est une estimation : le modèle ne connaît ni la météo ni le trafic du jour.")

def dashboard_tab():
    names = load("compagnies").set_index("airline_key")["nom"]
    c1, c2, _ = st.columns([1, 1, 2])
    a = c1.selectbox("Compagnie", ["Toutes"] + sorted(names), key="f_compagnie"); m = c2.selectbox("Mois", ["Tous"] + MONTHS, key="f_mois")
    def pick(name):
        d = load(name)
        if a != "Toutes": d = d[d.airline_key == names[names == a].index[0]]
        return d if m == "Tous" else d[d.mois == MONTHS.index(m) + 1]
    v, an, ca, ri = pick("vols"), pick("annulations"), pick("causes"), pick("risque")
    flown, cancelled = v.operes.sum(), an.annules.sum(); planned = flown + cancelled
    if not planned: st.info("Aucun vol pour ce choix. US Airways s'arrête en juin 2015 (fusion avec American)."); return
    kpis = [("Vols opérés", nb(flown)), ("Ponctualité (vols programmés)", pct(v.a_l_heure.sum() / planned)), ("Taux de retard (vols programmés)", pct(v.en_retard.sum() / planned)), ("Taux d'annulation", pct(cancelled / planned, 2))]
    for col, (k, x) in zip(st.columns(4), kpis): col.markdown(f'<div class="kpi">{k}<b>{x}</b></div>', unsafe_allow_html=True)
    st.write("")
    left, right = st.columns(2)
    with left:
        g = v.groupby("airline_key")[["operes", "a_l_heure"]].sum().join(an.groupby("airline_key")["annules"].sum()).fillna(0)
        g["p"] = 100 * g.a_l_heure / (g.operes + g.annules); g["nom"] = names; g = g.sort_values("p")
        f = go.Figure(go.Bar(x=g.p, y=g.nom, orientation="h", width=0.2 if len(g) == 1 else 0.8, marker_color=NAVY, text=[f"{nb(x, 1)} %" for x in g.p], textposition="inside", insidetextanchor="start", textangle=0, constraintext="none", textfont=dict(color="#fff", size=12), hovertemplate="%{y} : %{text}<extra></extra>"))
        f.add_vline(x=80, line_dash="dot", line_color="#7F7F7F", annotation_text="objectif 80 %", annotation_position="top"); f.update_xaxes(range=[0, 100], ticksuffix=" %")
        show(f, "Quelles compagnies sont les plus ponctuelles ?", "% des vols programmés arrivés à l'heure (définition BTS)", 400)
    with right:
        g = ca.assign(cause=ca.cause.replace({"Météo": "Autres", "Sécurité": "Autres"})).groupby("cause")["minutes"].sum().reindex(CAUSES).fillna(0)
        total = max(g.sum(), 1)
        f = go.Figure(go.Bar(x=list(g.index), y=g.values, marker_color=list(CAUSES.values()), text=[f"{nb(x / 1e6, 1)} M<br>{pct(x / total)}" if x >= 1e5 else f"{nb(x)}<br>{pct(x / total)}" for x in g], textposition="outside", cliponaxis=False,
                             customdata=[nb(x) for x in g], hovertemplate="%{x} : %{customdata} min<extra></extra>"))
        f.update_yaxes(range=[0, 1.2 * g.max()], showticklabels=False)
        show(f, "Quelles causes ? Minutes de retard par cause", f"{nb(g.sum())} minutes au total · Autres = Météo + Sécurité", 400)
    left, right = st.columns(2)
    with left:
        g = an.assign(motif=an.motif.replace({"Système aérien (NAS)": "Système aérien"})).pivot_table(index="mois", columns="motif", values="annules", aggfunc="sum", fill_value=0)
        f = go.Figure([go.Bar(name=k, x=[SHORT[i - 1] for i in g.index], y=g[k], width=0.2 if len(g) == 1 else 0.8, marker_color=col, customdata=[nb(x) for x in g[k]], hovertemplate="%{x}, " + k + " : %{customdata}<extra></extra>") for k, col in MOTIFS.items() if k in g])
        s = g.sum(axis=1); f.add_scatter(x=[SHORT[i - 1] for i in s.index], y=s, mode="text", text=[nb(x) for x in s], textposition="top center", showlegend=False, hoverinfo="skip")
        f.update_yaxes(range=[0, 1.15 * s.max()] if len(s) else None, showticklabels=False)
        show(f, "Quand ? Vols annulés par mois", "hauteur = vols annulés · couleurs = motifs", 360, legend=True, barmode="stack")
    with right:
        if ri.empty: st.info("Aucune prédiction pour ce mois : choisissez octobre, novembre ou décembre."); return
        g = ri.groupby("classe")[["vols", "somme_risque", "en_retard"]].sum().reindex(RISK).dropna()
        f = go.Figure([go.Bar(name=n, x=list(g.index), y=100 * y, marker_color=col, text=[pct(q) for q in y], textposition="outside", cliponaxis=False, customdata=[nb(q) for q in g.vols], hovertemplate="%{x}, " + n + " : %{text} (%{customdata} vols)<extra></extra>")
                       for n, y, col in (("Risque prédit", g.somme_risque / g.vols, NAVY), ("Retard observé", g.en_retard / g.vols, RED))])
        f.update_yaxes(rangemode="tozero", showticklabels=False)
        show(f, "Le risque prédit correspond-il au retard observé ?", f"{nb(g.vols.sum())} vols, {'octobre à décembre' if m == 'Tous' else m.lower()}, jamais vus par le modèle", 360, legend=True, barmode="group")

def powerbi_tab():
    left, right = st.columns([4, 1], vertical_alignment="center")
    left.markdown("##### Dashboard Power BI")
    left.markdown("Le rapport complet, en 7 pages. Pour changer de page, utilisez les boutons en haut du rapport.")
    right.link_button("Ouvrir en plein écran", POWERBI_URL, use_container_width=True)
    components.iframe(POWERBI_URL, height=750)  # page 16:9 et barre du bas de Power BI

one, two, three = st.tabs(["Prédiction", "Tableau de bord", "Dashboard Power BI"])
with one: prediction_tab()
with two: dashboard_tab()
with three: powerbi_tab()
