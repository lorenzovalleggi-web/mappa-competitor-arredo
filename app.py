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

        peso_fascia = (n_10 * 35.0) + (max(0, n_25 - n_10) * 18.0) + (max(0, n_50 - n_25) * 8.0)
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

    return pd.DataFrame(righe).sort_values(
        by=["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]
    ).reset_index(drop=True)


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

st.caption(
    f"Totale sedi caricate dal CSV: {len(df)} | Tipi: {df['tipo'].value_counts().to_dict()} "
    "| Legenda Marker: Rosso = PV MC, Blu = Magazzino MC, Giallo/Arancio = IKEA, Verde = Altri Competitor"
)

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
mostra_linee = st.sidebar.checkbox("Mostra linee PV → Competitor più vicino", value=True)
confronto_nazionale_comp = st.sidebar.checkbox(
    "Confronta PV filtrati con tutti i competitor del CSV",
    value=
