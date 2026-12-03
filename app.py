import hashlib
import math
from pathlib import Path
import folium
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Sedi & Competitor", layout="wide")
CSV_PATH = Path("punti_vendita.csv")
COLONNE = ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo", "lat", "lon"]

STILI = {
    "mondo_pv": ("Mondo Convenienza (PV)", "red", "home", "#dc2626", "Nostra Rete"),
    "mondo_mag": ("Mondo Convenienza (Magazzino)", "darkblue", "industry", "#1e3a8a", "Nostra Rete"),
    "ikea": ("IKEA", "orange", "shopping-bag", "#ea580c", "Competitor"),
    "conforama": ("Conforama", "green", "shopping-cart", "#16a34a", "Competitor"),
    "maisons": ("Maisons du Monde", "cadetblue", "couch", "#0e7490", "Competitor"),
    "jysk": ("JYSK", "purple", "tag", "#7e22ce", "Competitor"),
    "poltronesofa": ("Poltronesofà", "pink", "chair", "#db2777", "Competitor"),
    "dondi": ("Dondi Salotti", "darkgreen", "sofa", "#15803d", "Competitor"),
    "chateau": ("Chateau d'Ax", "beige", "couch", "#b45309", "Competitor"),
    "divani": ("Divani & Divani", "darkpurple", "couch", "#6d28d9", "Competitor"),
    "perdormire": ("Perdormire", "lightblue", "bed", "#0284c7", "Competitor"),
}
PALETTE = [
    ("blue", "#2563eb"), ("cadetblue", "#0891b2"), ("darkgreen", "#15803d"),
    ("lightgreen", "#65a30d"), ("orange", "#ea580c"), ("darkpurple", "#6d28d9"),
    ("pink", "#db2777"), ("beige", "#b45309"), ("lightblue", "#0284c7"), ("gray", "#4b5563"),
]


def stile_sede(insegna: str, tipo: str) -> dict:
    ins, tp = str(insegna).strip().lower(), str(tipo).strip().lower()
    k = (
        "mondo_mag" if "magazzino" in tp else
        "mondo_pv" if "mondo convenienza" in ins else
        "ikea" if "ikea" in ins else
        "conforama" if "conforama" in ins else
        "maisons" if "maisons du monde" in ins else
        "jysk" if "jysk" in ins else
        "poltronesofa" if "poltronesof" in ins else
        "dondi" if "dondi" in ins else
        "chateau" if "chateau" in ins else
        "divani" if "divani" in ins else
        "perdormire" if "perdormire" in ins else ""
    )
    if k:
        et, col, ic, hx, gr = STILI[k]
        return {"etichetta": et, "colore": col, "icona": ic, "hex": hx, "gruppo": gr}
    nome = str(insegna).strip() or "Altro"
    gr = "Competitor" if "competitor" in tp else "Altro"
    idx = int(hashlib.md5(nome.lower().encode()).hexdigest(), 16) % len(PALETTE)
    col, hx = PALETTE[idx]
    return {"etichetta": nome, "colore": col, "icona": "store" if gr == "Competitor" else "map-marker", "hex": hx, "gruppo": gr}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def piu_vicino(lat: float, lon: float, df_target: pd.DataFrame) -> tuple:
    if df_target.empty:
        return None, None
    migliore = min(
        ((haversine_km(lat, lon, float(r["lat"]), float(r["lon"])), r) for _, r in df_target.iterrows()),
        key=lambda x: x[0],
    )
    return migliore


def fmt_raggio(items: list) -> str:
    return "Nessuno" if not items else ", ".join(f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in items)


def calcola_pressione(df_pv: pd.DataFrame, df_comp: pd.DataFrame, df_mag: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()
    rows = []
    for _, pv in df_pv.iterrows():
        plat, plon = float(pv["lat"]), float(pv["lon"])
        dists = sorted(((haversine_km(plat, plon, float(c["lat"]), float(c["lon"])), c) for _, c in df_comp.iterrows()), key=lambda x: x[0])
        dmin, cmin = dists[0]
        dmag, cmag = piu_vicino(plat, plon, df_mag)
        e10, e25, e50 = [x for x in dists if x[0] <= 10], [x for x in dists if x[0] <= 25], [x for x in dists if x[0] <= 50]
        n10, n25, n50 = len(e10), len(e25), len(e50)
        score = min(100.0, round(n10 * 35 + max(0, n25 - n10) * 18 + max(0, n50 - n25) * 8 + max(0.0, (50 - min(dmin, 50)) / 50) * 25, 1))
        fascia = "Alta Pressione" if score >= 60 else ("Media Pressione" if score >= 30 else "Bassa Pressione")
        rows.append({
            "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}", "Regione": pv["regione"],
            "Provincia": pv["provincia"], "Città PV": pv["citta"], "Score Pressione": score,
            "Fascia Pressione": fascia, "Competitor <= 10 km": n10, "Competitor <= 25 km": n25,
            "Competitor <= 50 km": n50, "Dettaglio <= 10 km": fmt_raggio(e10),
            "Dettaglio <= 25 km": fmt_raggio(e25), "Dettaglio <= 50 km": fmt_raggio(e50),
            "Dist. Minima (km)": round(dmin, 2), "Competitor Più Vicino": cmin["insegna"],
            "Città Competitor": cmin["citta"],
            "Magazzino MC Più Vicino": f"{cmag['citta']} ({cmag['provincia']})" if cmag is not None else "N/D",
            "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
            "pv_lat": plat, "pv_lon": plon,
            "comp_lat": float(cmin["lat"]), "comp_lon": float(cmin["lon"]),
        })
    return pd.DataFrame(rows).sort_values(["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]).reset_index(drop=True)


def calcola_spazi_bianchi(df_comp: pd.DataFrame, df_pv_all: pd.DataFrame, df_mag_all: pd.DataFrame, soglia_km: int) -> pd.DataFrame:
    if df_comp.empty or df_pv_all.empty:
        return pd.DataFrame()
    rows = []
    for _, c in df_comp.iterrows():
        clat, clon = float(c["lat"]), float(c["lon"])
        dpv, pv_vic = piu_vicino(clat, clon, df_pv_all)
        if dpv is not None and dpv >= soglia_km:
            dmag, mag_vic = piu_vicino(clat, clon, df_mag_all)
            fattibilita = (
                "Alta (Magazzino <= 50 km)" if (dmag is not None and dmag <= 50)
                else ("Media (Magazzino <= 100 km)" if (dmag is not None and dmag <= 100)
                else "Da valutare (Magazzino > 100 km)")
            )
            rows.append({
                "Regione": c["regione"],
                "Provincia": c["provincia"],
                "Città Competitor": c["citta"],
                "Insegna Competitor": c["insegna"],
                "Dist. PV MC Più Vicino (km)": round(dpv, 1),
                "PV MC di Riferimento": f"{pv_vic['citta']} ({pv_vic['provincia']})",
                "Dist. Magazzino MC (km)": round(dmag, 1) if dmag is not None else None,
                "Magazzino MC di Riferimento": f"{mag_vic['citta']} ({mag_vic['provincia']})" if mag_vic is not None else "N/D",
                "Fattibilità Logistica": fattibilita,
            })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(["Dist. PV MC Più Vicino (km)", "Dist. Magazzino MC (km)"], ascending=[False, True]).reset_index(drop=True)


@st.cache_data
def load_csv(p_str: str, h: str) -> tuple:
    p = Path(p_str)
    if not p.exists():
        return pd.DataFrame(columns=COLONNE), 0
    raw = pd.read_csv(p, header=None, names=COLONNE, usecols=range(8), on_bad_lines="skip")
    if not raw.empty and str(raw.iloc[0]["insegna"]).strip().lower() == "insegna":
        raw = raw.iloc[1:].reset_index(drop=True)
    tot = len(raw)
    for col in ["insegna", "tipo", "regione", "citta", "indirizzo"]:
        raw[col] = raw[col].fillna("").astype(str).str.strip()
    raw["regione"] = raw["regione"].str.title()
    raw["provincia"] = raw["provincia"].fillna("").astype(str).str.strip().str.upper()
    raw["lat"] = pd.to_numeric(raw["lat"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    raw["lon"] = pd.to_numeric(raw["lon"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    ok = raw.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    return ok, tot - len(ok)


h_val = hashlib.md5(CSV_PATH.read_bytes()).hexdigest() if CSV_PATH.exists() else "missing"
df, scartate = load_csv(str(CSV_PATH), h_val)
st.title("Mappa Sedi & Pressione Competitiva")
if df.empty:
    st.error("Nessun dato valido in punti_vendita.csv.")
    st.stop()
if scartate > 0:
    st.warning(f"Attenzione: {scartate} righe del CSV ignorate per coordinate non valide.")

st.sidebar.header("Navigazione")
reg_attiva = st.sidebar.selectbox("Regione", ["Tutte le regioni"] + sorted(r for r in df["regione"].unique() if r), key="reg_box")
if st.sidebar.button("Reset tutti i filtri", use_container_width=True):
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand", "scroll_to_map"]:
        st.session_state.pop(k, None)
    st.rerun()

if st.session_state.get("prev_reg") != reg_attiva:
    st.session_state["prev_reg"] = reg_attiva
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
        st.session_state.pop(k, None)

df1 = df if reg_attiva == "Tutte le regioni" else df[df["regione"] == reg_attiva]

with st.sidebar.expander("Filtri avanzati (vuoto = mostra tutto)", expanded=False):
    prov_opts = sorted(p for p in df1["provincia"].unique() if p)
    prov_sel = st.multiselect("Provincia", prov_opts, key="prov_k", placeholder="Tutte le province")
    df2 = df1[df1["provincia"].isin(prov_sel)] if prov_sel else df1

    tipo_opts = sorted(t for t in df2["tipo"].unique() if t)
    tipo_sel = st.multiselect("Tipo sede", tipo_opts, key="tipo_k", placeholder="Tutti i tipi")
    df3 = df2[df2["tipo"].isin(tipo_sel)] if tipo_sel else df2

    ins_opts = sorted(i for i in df3["insegna"].unique() if i)
    ins_sel = st.multiselect("Insegna", ins_opts, key="ins_k", placeholder="Tutte le insegne")
    df_flt = df3[df3["insegna"].isin(ins_sel)] if ins_sel else df3

with st.sidebar.expander("Opzioni Pressione, Spazi Bianchi & Linee", expanded=False):
    fasce_sel = st.multiselect("Fascia Pressione PV", ["Alta Pressione", "Media Pressione", "Bassa Pressione"], default=["Alta Pressione", "Media Pressione", "Bassa Pressione"])
    soglia_ws = st.slider("Soglia Spazio Bianco (distanza min da PV MC in km)", 15, 100, 30, 5)
    raggio_max = st.slider("Raggio soglia linee (km)", 5, 200, 50, 5)
    mostra_linee = st.checkbox("Mostra linee PV -> 1° Competitor", value=True)
    confronto_naz = st.checkbox("Confronta con tutti i competitor del CSV", value=(reg_attiva == "Tutte le regioni"))

filtri_attivi = []
if prov_sel:
    filtri_attivi.append(f"Prov: {', '.join(prov_sel)}")
if tipo_sel:
    filtri_attivi.append(f"Tipo: {', '.join(tipo_sel)}")
if ins_sel:
    filtri_attivi.append(f"Insegna: {', '.join(ins_sel)}")
st.caption(f"Area: **{reg_attiva}** | Sedi caricate: **{len(df)}**" + (f" | Filtri: {' · '.join(filtri_attivi)}" if filtri_attivi else ""))

k1, k2, k3, k4 = st.columns(4)
k1.metric("Sedi visibili", len(df_flt))
k2.metric("Punti Vendita", int(df_flt["tipo"].str.lower().str.contains("punto vendita").sum()))
k3.metric("Magazzini", int(df_flt["tipo"].str.lower().str.contains("magazzino").sum()))
k4.metric("Competitor", int(df_flt["tipo"].str.lower().str.contains("competitor").sum()))

df_comp_area = df_flt[df_flt["tipo"].str.lower().str.contains("competitor")]
df_pv_all_mc = df[df["insegna"].str.lower().str.contains("mondo convenienza") & df["tipo"].str.lower().str.contains("punto vendita")]
df_mag_all_mc = df[df["insegna"].str.lower().str.contains("mondo convenienza") & df["tipo"].str.lower().str.contains("magazzino")]
df_pv = df_flt[df_flt["insegna"].str.lower().str.contains("mondo convenienza") & df_flt["tipo"].str.lower().str.contains("punto vendita")]

df_p_all = calcola_pressione(df_pv, df[df["tipo"].str.lower().str.contains("competitor")] if confronto_naz else df_comp_area, df_mag_all_mc)
df_p = df_p_all[df_p_all["Fascia Pressione"].isin(fasce_sel)].reset_index(drop=True) if not df_p_all.empty else df_p_all
df_ws = calcola_spazi_bianchi(df_comp_area, df_pv_all_mc, df_mag_all_mc, soglia_ws)

# --- NUOVO PANNELLO EXECUTIVE SUMMARY PER LA SEDE ---
with st.expander("Executive Summary & Insight Strategici per la Sede", expanded=True):
    ex1, ex2, ex3 = st.columns(3)
    if not df_p_all.empty:
        top_pv = df_p_all.iloc[0]
        dist_media_mag = df_p_all["Dist. Magazzino (km)"].dropna().mean()
        ex1.metric(
            "PV MC più esposto",
            f"{top_pv['Città PV']} ({top_pv['Provincia']})",
            f"Score {top_pv['Score Pressione']}/100 · {top_pv['Competitor <= 10 km']} comp. <= 10 km",
            delta_color="inverse",
        )
        ex2.metric(
            "Distanza media PV - Magazzino MC",
            f"{dist_media_mag:.1f} km" if pd.notna(dist_media_mag) else "N/D",
            "Copertura logistica rete attiva",
        )
    else:
        ex1.metric("PV MC più esposto", "Nessun PV nel filtro")
        ex2.metric("Distanza media PV - Magazzino MC", "N/D")

    prov_ws = df_ws["Provincia"].nunique() if not df_ws.empty else 0
    ex3.metric(
        f"Spazi Bianchi (>= {soglia_ws} km da PV MC)",
        f"{len(df_ws)} competitor",
        f"Distribuiti su {prov_ws} province",
    )

    tab_ws, tab_top_pv = st.tabs([
        f"Opportunità Spazi Bianchi ({len(df_ws)})",
        f"Classifica PV per Effetto Polo & Logistica ({len(df_p_all)})",
    ])
    with tab_ws:
        if df_ws.empty:
            st.info(f"Nessun competitor oltre {soglia_ws} km dai punti vendita Mondo Convenienza nell'area selezionata.")
        else:
            riep_ws = (
                df_ws.groupby(["Regione", "Provincia", "Fattibilità Logistica"], as_index=False)
                .agg(
                    Competitor_Presenti=("Insegna Competitor", "count"),
                    Principali_Insegne=("Insegna Competitor", lambda s: ", ".join(sorted(set(s))[:4])),
                    Dist_Media_PV_MC_km=("Dist. PV MC Più Vicino (km)", "mean"),
                    Dist_Min_Magazzino_km=("Dist. Magazzino MC (km)", "min"),
                    Magazzino_Rif=("Magazzino MC di Riferimento", "first"),
                )
                .sort_values(["Competitor_Presenti", "Dist_Min_Magazzino_km"], ascending=[False, True])
            )
            riep_ws["Dist_Media_PV_MC_km"] = riep_ws["Dist_Media_PV_MC_km"].round(1)
            st.markdown("**Sintesi aree scoperte da nostri PV (ordinate per densità competitor e vicinanza a un nostro Magazzino):**")
            st.dataframe(riep_ws, use_container_width=True, hide_index=True)
            with st.expander("Dettaglio puntuale competitor negli Spazi Bianchi"):
                st.dataframe(df_ws, use_container_width=True, hide_index=True)
            st.download_button(
                "Scarica CSV Spazi Bianchi per la Sede",
                data=df_ws.to_csv(index=False).encode("utf-8"),
                file_name="spazi_bianchi_mc.csv",
                mime="text/csv",
            )

    with tab_top_pv:
        if df_p_all.empty:
            st.info("Nessun Punto Vendita Mondo Convenienza nel filtro attivo.")
        else:
            cols_exec = [
                "PV Mondo Convenienza", "Regione", "Provincia", "Score Pressione",
                "Competitor <= 10 km", "Competitor <= 25 km", "Competitor Più Vicino",
                "Dist. Minima (km)", "Magazzino MC Più Vicino", "Dist. Magazzino (km)",
            ]
            st.dataframe(df_p_all[cols_exec], use_container_width=True, hide_index=True)

st.subheader(f"Dettaglio Competitor — {reg_attiva}")
if df_comp_area.empty:
    st.info("Nessun competitor nel perimetro selezionato.")
else:
    riep = df_comp_area.groupby("insegna", as_index=False).agg(Sedi=("citta", "count"), Province=("provincia", lambda s: ", ".join(sorted(set(p for p in s if p)))), Città=("citta", lambda s: ", ".join(sorted(set(c for c in s if c))))).sort_values(["Sedi", "insegna"], ascending=[False, True])
    st.dataframe(riep, use_container_width=True, hide_index=True)
    with st.expander(f"Elenco sedi competitor ({len(df_comp_area)})", expanded=False):
        st.dataframe(df_comp_area[["insegna", "provincia", "citta", "indirizzo"]].sort_values(["insegna", "provincia", "citta"]), use_container_width=True, hide_index=True)

if not df_p_all.empty:
    critici = df_p_all[df_p_all["Fascia Pressione"] == "Alta Pressione"]
    st.subheader("Focus PV Critici in Alta Pressione")
    if critici.empty:
        st.info("Nessun PV in Alta Pressione nel perimetro selezionato.")
    else:
        for _, cr in critici.iterrows():
            st.error(f"**{cr['PV Mondo Convenienza']}** ({cr['Provincia']}) — Score **{cr['Score Pressione']} / 100** | 1°: **{cr['Competitor Più Vicino']}** a **{cr['Dist. Minima (km)']} km** ({cr['Città Competitor']}) | Magazzino rif.: **{cr['Magazzino MC Più Vicino']}** ({cr['Dist. Magazzino (km)']} km)")
            with st.expander(f"Competitor entro 10, 25 e 50 km — {cr['Città PV']}"):
                st.markdown(f"- **Entro 10 km ({cr['Competitor <= 10 km']}):** {cr['Dettaglio <= 10 km']}\n- **Entro 25 km ({cr['Competitor <= 25 km']}):** {cr['Dettaglio <= 25 km']}\n- **Entro 50 km ({cr['Competitor <= 50 km']}):** {cr['Dettaglio <= 50 km']}")

st.subheader(f"Mappa — {reg_attiva}")
if df_flt.empty:
    st.warning("Nessuna sede corrisponde ai filtri selezionati.")
else:
    voci = {}
    for _, r in df_flt.iterrows():
        s = stile_sede(r["insegna"], r["tipo"])
        gk = f"{s['gruppo']}|{s['etichetta']}|{s['hex']}"
        voci.setdefault(gk, {"etichetta": s["etichetta"], "hex": s["hex"], "gruppo": s["gruppo"], "n": 0})["n"] += 1

    focus_brand = st.session_state.get("focus_brand")
    with st.expander("Legenda (clicca su un marchio per zoomare sulla mappa)", expanded=True):
        if focus_brand:
            c_f1, c_f2 = st.columns([3, 1])
            c_f1.info(f"Focus mappa attivo su: **{focus_brand}** (+ Nostra Rete per riferimento)")
            if c_f2.button("Mostra tutti i marchi", use_container_width=True):
                st.session_state.pop("focus_brand", None)
                st.session_state["scroll_to_map"] = True
                st.rerun()

        l1, l2 = st.columns(2)
        for col_box, titolo, cond in [(l1, "**Nostra Rete**", lambda g: g != "Competitor"), (l2, "**Competitor**", lambda g: g == "Competitor")]:
            with col_box:
                st.markdown(titolo)
                for idx_v, v in enumerate(voci.values()):
                    if cond(v["gruppo"]):
                        attivo = focus_brand == v["etichetta"]
                        b1, b2 = st.columns([0.1, 0.9])
                        b1.markdown(f'<div style="width:14px;height:14px;border-radius:50%;background:{v["hex"]};margin-top:10px;"></div>', unsafe_allow_html=True)
                        if b2.button(f"{'▶ ' if attivo else ''}{v['etichetta']} ({v['n']})", key=f"leg_{idx_v}_{v['etichetta']}", use_container_width=True, type="primary" if attivo else "secondary"):
                            st.session_state["focus_brand"] = None if attivo else v["etichetta"]
                            st.session_state["scroll_to_map"] = True
                            st.rerun()

    st.markdown('<div id="mappa-focus"></div>', unsafe_allow_html=True)
    if st.session_state.pop("scroll_to_map", False):
        components.html("<script>const el=window.parent.document.getElementById('mappa-focus');if(el){el.scrollIntoView({behavior:'smooth',block:'start'});}</script>", height=0)

    if focus_brand:
        df_mappa = df_flt[df_flt.apply(lambda r: stile_sede(r["insegna"], r["tipo"])["etichetta"] == focus_brand or stile_sede(r["insegna"], r["tipo"])["gruppo"] != "Competitor", axis=1)]
        df_focus_solo = df_flt[df_flt.apply(lambda r: stile_sede(r["insegna"], r["tipo"])["etichetta"] == focus_brand, axis=1)]
    else:
        df_mappa, df_focus_solo = df_flt, df_flt

    mappa = folium.Map(location=[float(df_mappa["lat"].mean()), float(df_mappa["lon"].mean())], zoom_start=8 if reg_attiva != "Tutte le regioni" else 6, tiles="OpenStreetMap")
    for _, r in df_mappa.iterrows():
        s = stile_sede(r["insegna"], r["tipo"])
        folium.Marker([float(r["lat"]), float(r["lon"])], tooltip=f"{r['insegna']} | {r['citta']} ({r['provincia']})", popup=f"<b>{r['insegna']}</b> ({r['tipo']})<br>{r['citta']} ({r['provincia']})<br>{r['indirizzo']}", icon=folium.Icon(color=s["colore"], icon=s["icona"], prefix="fa")).add_to(mappa)

    if mostra_linee and not df_p.empty and not focus_brand:
        for _, r in df_p.iterrows():
            vic = bool(r["Dist. Minima (km)"] <= raggio_max)
            folium.PolyLine([[float(r["pv_lat"]), float(r["pv_lon"])], [float(r["comp_lat"]), float(r["comp_lon"])]], color="#dc2626" if vic else "#475569", weight=3 if vic else 2, opacity=0.85 if vic else 0.45, dash_array=None if vic else "5, 5", tooltip=f"{r['PV Mondo Convenienza']} <-> {r['Competitor Più Vicino']}: {r['Dist. Minima (km)']} km").add_to(mappa)

    bounds_df = df_focus_solo if (focus_brand and not df_focus_solo.empty) else df_mappa
    if len(bounds_df) > 1 and (reg_attiva != "Tutte le regioni" or focus_brand):
        mappa.fit_bounds([[float(bounds_df["lat"].min()), float(bounds_df["lon"].min())], [float(bounds_df["lat"].max()), float(bounds_df["lon"].max())]], padding=(25, 25))
    elif len(bounds_df) == 1:
        mappa.location = [float(bounds_df.iloc[0]["lat"]), float(bounds_df.iloc[0]["lon"])]
        mappa.zoom_start = 13

    st_folium(mappa, width=1200, height=550, key=f"map_{reg_attiva}_{focus_brand}_{len(df_mappa)}", returned_objects=[])

st.subheader("Indice di Pressione Competitiva")
if df_p.empty:
    st.info("Nessun Punto Vendita corrisponde ai filtri selezionati.")
else:
    tab = df_p.drop(columns=["pv_lat", "pv_lon", "comp_lat", "comp_lon"])
    st.dataframe(tab, use_container_width=True, hide_index=True)
    st.download_button("Scarica CSV Pressione Competitiva", data=tab.to_csv(index=False).encode("utf-8"), file_name="pressione_competitiva_mc.csv", mime="text/csv")

with st.expander("Tabella dati filtrati"):
    st.dataframe(df_flt, use_container_width=True, hide_index=True)
