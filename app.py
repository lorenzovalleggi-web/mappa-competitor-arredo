import hashlib
import math
from pathlib import Path
from branca.element import MacroElement, Template
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Sedi & Competitor", layout="wide")

CSV_PATH = Path("punti_vendita.csv")
COLONNE_ATTESE = ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo", "lat", "lon"]

STILE_MARCHI = {
    "mondo_pv": {
        "etichetta": "Mondo Convenienza (Punto Vendita)",
        "colore_folium": "red",
        "icona_fa": "home",
        "hex": "#dc2626",
        "gruppo": "Nostra Rete",
    },
    "mondo_mag": {
        "etichetta": "Mondo Convenienza (Magazzino)",
        "colore_folium": "darkblue",
        "icona_fa": "industry",
        "hex": "#1e3a8a",
        "gruppo": "Nostra Rete",
    },
    "ikea": {
        "etichetta": "IKEA",
        "colore_folium": "orange",
        "icona_fa": "shopping-bag",
        "hex": "#ea580c",
        "gruppo": "Competitor",
    },
    "conforama": {
        "etichetta": "Conforama",
        "colore_folium": "green",
        "icona_fa": "shopping-cart",
        "hex": "#16a34a",
        "gruppo": "Competitor",
    },
    "maisons": {
        "etichetta": "Maisons du Monde",
        "colore_folium": "cadetblue",
        "icona_fa": "couch",
        "hex": "#0e7490",
        "gruppo": "Competitor",
    },
    "jysk": {
        "etichetta": "JYSK",
        "colore_folium": "purple",
        "icona_fa": "tag",
        "hex": "#7e22ce",
        "gruppo": "Competitor",
    },
    "poltronesofa": {
        "etichetta": "Poltronesofà",
        "colore_folium": "pink",
        "icona_fa": "chair",
        "hex": "#db2777",
        "gruppo": "Competitor",
    },
    "dondi": {
        "etichetta": "Dondi Salotti",
        "colore_folium": "darkgreen",
        "icona_fa": "sofa",
        "hex": "#15803d",
        "gruppo": "Competitor",
    },
    "altro_comp": {
        "etichetta": "Altri Competitor",
        "colore_folium": "lightgreen",
        "icona_fa": "store",
        "hex": "#65a30d",
        "gruppo": "Competitor",
    },
    "altro": {
        "etichetta": "Altre Sedi",
        "colore_folium": "gray",
        "icona_fa": "map-marker",
        "hex": "#4b5563",
        "gruppo": "Altro",
    },
}


def classifica_stile_sede(insegna: str, tipo: str) -> dict:
    ins = str(insegna).strip().lower()
    tp = str(tipo).strip().lower()

    if "magazzino" in tp:
        return STILE_MARCHI["mondo_mag"]
    if "mondo convenienza" in ins:
        return STILE_MARCHI["mondo_pv"]
    if "ikea" in ins:
        return STILE_MARCHI["ikea"]
    if "conforama" in ins:
        return STILE_MARCHI["conforama"]
    if "maisons du monde" in ins:
        return STILE_MARCHI["maisons"]
    if "jysk" in ins:
        return STILE_MARCHI["jysk"]
    if "poltronesof" in ins:
        return STILE_MARCHI["poltronesofa"]
    if "dondi" in ins:
        return STILE_MARCHI["dondi"]
    if "competitor" in tp:
        base = dict(STILE_MARCHI["altro_comp"])
        if insegna.strip():
            base["etichetta"] = insegna.strip()
        return base

    base = dict(STILE_MARCHI["altro"])
    if insegna.strip():
        base["etichetta"] = insegna.strip()
    return base


def aggiungi_legenda_folium(mappa: folium.Map, voci_legenda: list[dict]) -> None:
    if not voci_legenda:
        return

    righe_html = []
    for voce in voci_legenda:
        righe_html.append(
            f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;font-size:12px;color:#111827;">'
            f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;'
            f'background:{voce["hex"]};border:1px solid #1f2937;flex-shrink:0;"></span>'
            f'<span>{voce["etichetta"]}</span>'
            f'</div>'
        )

    blocco_righe = "".join(righe_html)
    template_html = f"""
    {{% macro html(this, kwargs) %}}
    <div style="
        position: fixed;
        bottom: 24px;
        left: 16px;
        z-index: 9999;
        background: rgba(255, 255, 255, 0.94);
        border: 1px solid #d1d5db;
        border-radius: 8px;
        padding: 10px 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        max-height: 260px;
        overflow-y: auto;
        font-family: sans-serif;
    ">
        <div style="font-weight:700;font-size:12px;margin-bottom:6px;color:#111827;border-bottom:1px solid #e5e7eb;padding-bottom:4px;">
            Legenda Marchi &amp; Sedi
        </div>
        {blocco_righe}
    </div>
    {{% endmacro %}}
    """
    macro = MacroElement()
    macro._template = Template(template_html)
    mappa.get_root().add_child(macro)


def _hash_file(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.md5(path.read_bytes()).hexdigest()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    raggio_terra_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return raggio_terra_km * c


def calcola_pressione_competitiva(df_pv: pd.DataFrame, df_comp: pd.DataFrame) -> pd.DataFrame:
    colonne_vuote = [
        "PV Mondo Convenienza",
        "Regione",
        "Provincia",
        "Città PV",
        "Score Pressione",
        "Fascia Pressione",
        "Competitor <= 10 km",
        "Competitor <= 25 km",
        "Competitor <= 50 km",
        "Dist. Minima (km)",
        "Competitor Più Vicino",
        "Città Competitor",
        "pv_lat",
        "pv_lon",
        "comp_lat",
        "comp_lon",
    ]
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame(columns=colonne_vuote)

    righe = []
    for _, pv in df_pv.iterrows():
        pv_lat = float(pv["lat"])
        pv_lon = float(pv["lon"])

        distanze = []
        for _, comp in df_comp.iterrows():
            comp_lat = float(comp["lat"])
            comp_lon = float(comp["lon"])
            d = haversine_km(pv_lat, pv_lon, comp_lat, comp_lon)
            distanze.append((d, comp))

        distanze.sort(key=lambda item: item[0])
        dist_min, comp_min = distanze[0]

        n_10 = sum(1 for d, _ in distanze if d <= 10.0)
        n_25 = sum(1 for d, _ in distanze if d <= 25.0)
        n_50 = sum(1 for d, _ in distanze if d <= 50.0)

        peso_fascia = (
            (n_10 * 35.0)
            + (max(0, n_25 - n_10) * 18.0)
            + (max(0, n_50 - n_25) * 8.0)
        )
        bonus_vicinanza = max(0.0, (50.0 - min(dist_min, 50.0)) / 50.0) * 25.0
        score = min(100.0, round(peso_fascia + bonus_vicinanza, 1))

        if score >= 60.0:
            fascia = "Alta Pressione"
        elif score >= 30.0:
            fascia = "Media Pressione"
        else:
            fascia = "Bassa Pressione"

        righe.append(
            {
                "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}",
                "Regione": pv["regione"],
                "Provincia": pv["provincia"],
                "Città PV": pv["citta"],
                "Score Pressione": score,
                "Fascia Pressione": fascia,
                "Competitor <= 10 km": n_10,
                "Competitor <= 25 km": n_25,
                "Competitor <= 50 km": n_50,
                "Dist. Minima (km)": round(dist_min, 2),
                "Competitor Più Vicino": comp_min["insegna"],
                "Città Competitor": comp_min["citta"],
                "pv_lat": pv_lat,
                "pv_lon": pv_lon,
                "comp_lat": float(comp_min["lat"]),
                "comp_lon": float(comp_min["lon"]),
            }
        )

    return (
        pd.DataFrame(righe)
        .sort_values(by=["Score Pressione", "Dist. Minima (km)"], ascending=[False, True])
        .reset_index(drop=True)
    )


@st.cache_data
def carica_dati(path_str: str, file_hash: str) -> pd.DataFrame:
    path = Path(path_str)
    if not path.exists():
        return pd.DataFrame(columns=COLONNE_ATTESE)

    df = pd.read_csv(
        path,
        header=None,
        names=COLONNE_ATTESE,
        usecols=range(8),
        on_bad_lines="skip",
    )

    if not df.empty and str(df.iloc[0]["insegna"]).strip().lower() == "insegna":
        df = df.iloc[1:].reset_index(drop=True)

    for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df = df.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    return df


df = carica_dati(str(CSV_PATH), _hash_file(CSV_PATH))

st.title("Mappa Sedi & Pressione Competitiva")

if df.empty:
    st.error("Nessun dato valido trovato in punti_vendita.csv.")
    st.stop()

st.caption(f"Totale sedi caricate dal CSV: {len(df)} | Tipi: {df['tipo'].value_counts().to_dict()}")

st.sidebar.header("Filtri Mappa")

regioni = sorted(r for r in df["regione"].unique() if r)
regioni_sel = st.sidebar.multiselect("Regione", regioni, default=regioni)

df_step1 = df[df["regione"].isin(regioni_sel)] if regioni_sel else df.iloc[0:0]

province = sorted(p for p in df_step1["provincia"].unique() if p)
province_sel = st.sidebar.multiselect("Provincia", province, default=province)

df_step2 = df_step1[df_step1["provincia"].isin(province_sel)] if province_sel else df_step1.iloc[0:0]

tipi = sorted(t for t in df_step2["tipo"].unique() if t)
tipi_sel = st.sidebar.multiselect("Tipo sede", tipi, default=tipi)

df_filtrato = df_step2[df_step2["tipo"].isin(tipi_sel)] if tipi_sel else df_step2.iloc[0:0]

st.sidebar.header("Analisi Pressione Competitiva")
raggio_max_km = st.sidebar.slider("Raggio soglia linee/mappa (km)", min_value=5, max_value=200, value=50, step=5)
mostra_linee = st.sidebar.checkbox("Mostra linee PV -> Competitor più vicino", value=True)
confronto_nazionale_comp = st.sidebar.checkbox(
    "Confronta PV filtrati con tutti i competitor del CSV",
    value=True,
    help="Se disattivato, valuta solo i competitor inclusi nei filtri geografici correnti.",
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sedi visibili", len(df_filtrato))
c2.metric("Punti Vendita", int(df_filtrato["tipo"].str.lower().str.contains("punto vendita").sum()))
c3.metric("Magazzini", int(df_filtrato["tipo"].str.lower().str.contains("magazzino").sum()))
c4.metric("Competitor", int(df_filtrato["tipo"].str.lower().str.contains("competitor").sum()))

df_pv_base = df_filtrato[
    df_filtrato["insegna"].str.lower().str.contains("mondo convenienza")
    & df_filtrato["tipo"].str.lower().str.contains("punto vendita")
]
df_comp_base = (
    df[df["tipo"].str.lower().str.contains("competitor")]
    if confronto_nazionale_comp
    else df_filtrato[df_filtrato["tipo"].str.lower().str.contains("competitor")]
)

df_pressione = calcola_pressione_competitiva(df_pv_base, df_comp_base)

if not df_pressione.empty:
    alta_pressione = int((df_pressione["Fascia Pressione"] == "Alta Pressione").sum())
    score_medio = round(float(df_pressione["Score Pressione"].mean()), 1)
    dist_min_media = round(float(df_pressione["Dist. Minima (km)"].mean()), 2)

    k1, k2, k3 = st.columns(3)
    k1.metric("PV in Alta Pressione", f"{alta_pressione} / {len(df_pressione)}")
    k2.metric("Score pressione medio", f"{score_medio} / 100")
    k3.metric("Distanza media 1° competitor", f"{dist_min_media} km")

if df_filtrato.empty:
    st.warning("Nessuna sede corrisponde ai filtri selezionati.")
else:
    voci_uniche = {}
    for _, row in df_filtrato.iterrows():
        stile = classifica_stile_sede(row["insegna"], row["tipo"])
        chiave = f"{stile['gruppo']}|{stile['etichetta']}|{stile['hex']}"
        if chiave not in voci_uniche:
            voci_uniche[chiave] = {
                "etichetta": stile["etichetta"],
                "hex": stile["hex"],
                "gruppo": stile["gruppo"],
                "conteggio": 0,
            }
        voci_uniche[chiave]["conteggio"] += 1

    voci_legenda = list(voci_uniche.values())
    voci_nostra_rete = [v for v in voci_legenda if v["gruppo"] == "Nostra Rete"]
    voci_competitor = [v for v in voci_legenda if v["gruppo"] == "Competitor"]
    voci_altro = [v for v in voci_legenda if v["gruppo"] not in ("Nostra Rete", "Competitor")]

    with st.expander("Legenda Marchi Punti Vendita e Competitor", expanded=True):
        col_pv, col_comp = st.columns(2)
        with col_pv:
            st.markdown("**Nostra Rete (Mondo Convenienza)**")
            for v in voci_nostra_rete + voci_altro:
                st.markdown(
                    f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;'
                    f'background:{v["hex"]};margin-right:8px;border:1px solid #1f2937;"></span>'
                    f'**{v["etichetta"]}** ({v["conteggio"]})',
                    unsafe_allow_html=True,
                )
        with col_comp:
            st.markdown("**Competitor**")
            if voci_competitor:
                for v in voci_competitor:
                    st.markdown(
                        f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;'
                        f'background:{v["hex"]};margin-right:8px;border:1px solid #1f2937;"></span>'
                        f'**{v["etichetta"]}** ({v["conteggio"]})',
                        unsafe_allow_html=True,
                    )
            else:
                st.caption("Nessun competitor presente nei filtri correnti.")

    centro_lat = float(df_filtrato["lat"].mean())
    centro_lon = float(df_filtrato["lon"].mean())
    mappa = folium.Map(location=[centro_lat, centro_lon], zoom_start=6, tiles="OpenStreetMap")

    for _, row in df_filtrato.iterrows():
        stile = classifica_stile_sede(row["insegna"], row["tipo"])
        popup_testo = (
            f"<b>{row['insegna']}</b> ({row['tipo']})<br>"
            f"{row['citta']} ({row['provincia']}) - {row['regione']}<br>"
            f"{row['indirizzo']}"
        )

        folium.Marker(
            location=[float(row["lat"]), float(row["lon"])],
            tooltip=f"{row['insegna']} | {row['citta']} ({row['provincia']})",
            popup=folium.Popup(popup_testo, max_width=260),
            icon=folium.Icon(color=stile["colore_folium"], icon=stile["icona_fa"], prefix="fa"),
        ).add_to(mappa)

    if mostra_linee and not df_pressione.empty:
        for _, r in df_pressione.iterrows():
            sotto_soglia = bool(r["Dist. Minima (km)"] <= raggio_max_km)
            polyline_kwargs = {
                "locations": [
                    [float(r["pv_lat"]), float(r["pv_lon"])],
                    [float(r["comp_lat"]), float(r["comp_lon"])],
                ],
                "color": "#dc2626" if sotto_soglia else "#475569",
                "weight": 3 if sotto_soglia else 2,
                "opacity": 0.85 if sotto_soglia else 0.45,
                "tooltip": (
                    f"{r['PV Mondo Convenienza']} <-> {r['Competitor Più Vicino']} "
                    f"({r['Città Competitor']}): {r['Dist. Minima (km)']} km | Score {r['Score Pressione']}"
                ),
            }
            if not sotto_soglia:
                polyline_kwargs["dash_array"] = "5, 5"

            folium.PolyLine(**polyline_kwargs).add_to(mappa)

    aggiungi_legenda_folium(mappa, voci_legenda)
    st_folium(mappa, width=1200, height=550)

st.subheader("Indice di Pressione Competitiva per Punto Vendita")
if df_pressione.empty:
    st.info("Aggiungi almeno un Punto Vendita Mondo Convenienza e un Competitor per calcolare lo score.")
else:
    tabella_pressione = df_pressione.drop(columns=["pv_lat", "pv_lon", "comp_lat", "comp_lon"]).copy()
    st.dataframe(tabella_pressione, use_container_width=True, hide_index=True)

    csv_export = tabella_pressione.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Scarica report Pressione Competitiva (CSV)",
        data=csv_export,
        file_name="pressione_competitiva_mc.csv",
        mime="text/csv",
    )

with st.expander("Tabella dati filtrati"):
    st.dataframe(df_filtrato, use_container_width=True, hide_index=True)
