import hashlib
import math
from pathlib import Path
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Sedi & Competitor", layout="wide")

CSV_PATH = Path("punti_vendita.csv")
COLONNE_ATTESE = ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo", "lat", "lon"]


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


def calcola_prossimita_competitor(df_pv: pd.DataFrame, df_comp: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame(
            columns=[
                "PV Mondo Convenienza",
                "Regione",
                "Provincia",
                "Città PV",
                "Competitor Più Vicino",
                "Città Competitor",
                "Provincia Competitor",
                "Distanza (km)",
                "pv_lat",
                "pv_lon",
                "comp_lat",
                "comp_lon",
            ]
        )

    righe = []
    for _, pv in df_pv.iterrows():
        pv_lat = float(pv["lat"])
        pv_lon = float(pv["lon"])

        miglior_dist = None
        miglior_comp = None

        for _, comp in df_comp.iterrows():
            comp_lat = float(comp["lat"])
            comp_lon = float(comp["lon"])
            dist = haversine_km(pv_lat, pv_lon, comp_lat, comp_lon)

            if miglior_dist is None or dist < miglior_dist:
                miglior_dist = dist
                miglior_comp = comp

        if miglior_comp is not None and miglior_dist is not None:
            righe.append(
                {
                    "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}",
                    "Regione": pv["regione"],
                    "Provincia": pv["provincia"],
                    "Città PV": pv["citta"],
                    "Competitor Più Vicino": miglior_comp["insegna"],
                    "Città Competitor": miglior_comp["citta"],
                    "Provincia Competitor": miglior_comp["provincia"],
                    "Distanza (km)": round(miglior_dist, 2),
                    "pv_lat": pv_lat,
                    "pv_lon": pv_lon,
                    "comp_lat": float(miglior_comp["lat"]),
                    "comp_lon": float(miglior_comp["lon"]),
                }
            )

    return pd.DataFrame(righe).sort_values("Distanza (km)", ascending=True).reset_index(drop=True)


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

st.title("Mappa Punti Vendita, Magazzini e Competitor")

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

st.sidebar.header("Analisi Prossimità (Haversine)")
raggio_max_km = st.sidebar.slider("Raggio soglia competitor (km)", min_value=5, max_value=200, value=50, step=5)
mostra_linee = st.sidebar.checkbox("Mostra linee PV → Competitor più vicino", value=True)
confronto_nazionale_comp = st.sidebar.checkbox(
    "Confronta PV filtrati con tutti i competitor del CSV",
    value=True,
    help="Se disattivato, calcola la distanza solo verso i competitor presenti nel filtro geografico corrente.",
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

df_prossimita = calcola_prossimita_competitor(df_pv_base, df_comp_base)

if not df_prossimita.empty:
    dentro_raggio = int((df_prossimita["Distanza (km)"] <= raggio_max_km).sum())
    dist_media = round(float(df_prossimita["Distanza (km)"].mean()), 2)
    dist_min = round(float(df_prossimita["Distanza (km)"].min()), 2)

    k1, k2, k3 = st.columns(3)
    k1.metric(f"PV con competitor entro {raggio_max_km} km", f"{dentro_raggio} / {len(df_prossimita)}")
    k2.metric("Distanza media competitor più vicino", f"{dist_media} km")
    k3.metric("Distanza minima registrata", f"{dist_min} km")

if df_filtrato.empty:
    st.warning("Nessuna sede corrisponde ai filtri selezionati.")
else:
    centro_lat = float(df_filtrato["lat"].mean())
    centro_lon = float(df_filtrato["lon"].mean())
    mappa = folium.Map(location=[centro_lat, centro_lon], zoom_start=6, tiles="OpenStreetMap")

    for _, row in df_filtrato.iterrows():
        tipo_low = str(row["tipo"]).lower()
        insegna_low = str(row["insegna"]).lower()

        if "magazzino" in tipo_low:
            colore = "darkblue"
            icona = "industry"
        elif "competitor" in tipo_low:
            colore = "green"
            icona = "shopping-cart"
        elif "mondo convenienza" in insegna_low:
            colore = "red"
            icona = "home"
        else:
            colore = "orange"
            icona = "map-marker"

        popup_testo = (
            f"<b>{row['insegna']}</b> ({row['tipo']})<br>"
            f"{row['citta']} ({row['provincia']}) - {row['regione']}<br>"
            f"{row['indirizzo']}"
        )

        folium.Marker(
            location=[float(row["lat"]), float(row["lon"])],
            tooltip=f"{row['insegna']} | {row['citta']} ({row['provincia']})",
            popup=folium.Popup(popup_testo, max_width=260),
            icon=folium.Icon(color=colore, icon=icona, prefix="fa"),
        ).add_to(mappa)

    if mostra_linee and not df_prossimita.empty:
        for _, r in df_prossimita.iterrows():
            sotto_soglia = bool(r["Distanza (km)"] <= raggio_max_km)
            polyline_kwargs = {
                "locations": [
                    [float(r["pv_lat"]), float(r["pv_lon"])],
                    [float(r["comp_lat"]), float(r["comp_lon"])],
                ],
                "color": "#dc2626" if sotto_soglia else "#475569",
                "weight": 3 if sotto_soglia else 2,
                "opacity": 0.85 if sotto_soglia else 0.45,
                "tooltip": (
                    f"{r['PV Mondo Convenienza']} ↔ {r['Competitor Più Vicino']} "
                    f"({r['Città Competitor']}): {r['Distanza (km)']} km"
                ),
            }
            if not sotto_soglia:
                polyline_kwargs["dash_array"] = "5, 5"

            folium.PolyLine(**polyline_kwargs).add_to(mappa)

    st_folium(mappa, width=1200, height=550)

st.subheader("Prossimità Competitor Più Vicino (Distanza Haversine)")
if df_prossimita.empty:
    st.info("Aggiungi almeno un Punto Vendita Mondo Convenienza e un Competitor per calcolare la distanza Haversine.")
else:
    tabella_vista = df_prossimita.drop(columns=["pv_lat", "pv_lon", "comp_lat", "comp_lon"]).copy()
    tabella_vista[f"Entro {raggio_max_km} km"] = df_prossimita["Distanza (km)"] <= raggio_max_km
    st.dataframe(tabella_vista, use_container_width=True, hide_index=True)

with st.expander("Tabella dati filtrati"):
    st.dataframe(df_filtrato, use_container_width=True, hide_index=True)
