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

STILE_MARCHI = {
    "mondo_pv": ("Mondo Convenienza (PV)", "red", "home", "#dc2626", "Nostra Rete"),
    "mondo_mag": ("Mondo Convenienza (Magazzino)", "darkblue", "industry", "#1e3a8a", "Nostra Rete"),
    "ikea": ("IKEA", "orange", "shopping-bag", "#ea580c", "Competitor"),
    "conforama": ("Conforama", "green", "shopping-cart", "#16a34a", "Competitor"),
    "maisons": ("Maisons du Monde", "cadetblue", "couch", "#0e7490", "Competitor"),
    "jysk": ("JYSK", "purple", "tag", "#7e22ce", "Competitor"),
    "poltronesofa": ("Poltronesofà", "pink", "chair", "#db2777", "Competitor"),
    "dondi": ("Dondi Salotti", "darkgreen", "sofa", "#15803d", "Competitor"),
    "altro_comp": ("Altri Competitor", "lightgreen", "store", "#65a30d", "Competitor"),
    "altro": ("Altre Sedi", "gray", "map-marker", "#4b5563", "Altro"),
}


def classifica_stile_sede(insegna: str, tipo: str) -> dict:
    ins = str(insegna).strip().lower()
    tp = str(tipo).strip().lower()

    if "magazzino" in tp:
        chiave = "mondo_mag"
    elif "mondo convenienza" in ins:
        chiave = "mondo_pv"
    elif "ikea" in ins:
        chiave = "ikea"
    elif "conforama" in ins:
        chiave = "conforama"
    elif "maisons du monde" in ins:
        chiave = "maisons"
    elif "jysk" in ins:
        chiave = "jysk"
    elif "poltronesof" in ins:
        chiave = "poltronesofa"
    elif "dondi" in ins:
        chiave = "dondi"
    elif "competitor" in tp:
        chiave = "altro_comp"
    else:
        chiave = "altro"

    etichetta, colore, icona, hex_col, gruppo = STILE_MARCHI[chiave]
    if chiave in ("altro_comp", "altro") and insegna.strip():
        etichetta = insegna.strip()

    return {
        "etichetta": etichetta,
        "colore_folium": colore,
        "icona_fa": icona,
        "hex": hex_col,
        "gruppo": gruppo,
    }


def _hash_file(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest() if path.exists() else "missing"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    return 6371.0 * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _formatta_dettaglio(elementi: list[tuple[float, pd.Series]]) -> str:
    if not elementi:
        return "Nessuno"
    return ", ".join(f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in elementi)


def calcola_pressione_competitiva(df_pv: pd.DataFrame, df_comp: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()

    righe = []
    for _, pv in df_pv.iterrows():
        pv_lat, pv_lon = float(pv["lat"]), float(pv["lon"])
        distanze = sorted(
            ((haversine_km(pv_lat, pv_lon, float(c["lat"]), float(c["lon"])), c) for _, c in df_comp.iterrows()),
            key=lambda x: x[0],
        )
        dist_min, comp_min = distanze[0]

        e10 = [(d, c) for d, c in distanze if d <= 10.0]
        e25 = [(d, c) for d, c in distanze if d <= 25.0]
        e50 = [(d, c) for d, c in distanze if d <= 50.0]
        n10, n25, n50 = len(e10), len(e25), len(e50)

        peso = (n10 * 35.0) + (max(0, n25 - n10) * 18.0) + (max(0, n50 - n25) * 8.0)
        bonus = max(0.0, (50.0 - min(dist_min, 50.0)) / 50.0) * 25.0
        score = min(100.0, round(peso + bonus, 1))
        fascia = "Alta Pressione" if score >= 60.0 else ("Media Pressione" if score >= 30.0 else "Bassa Pressione")

        righe.append({
            "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}",
            "Regione": pv["regione"],
            "Provincia": pv["provincia"],
            "Città PV": pv["citta"],
            "Score Pressione": score,
            "Fascia Pressione": fascia,
            "Competitor <= 10 km": n10,
            "Competitor <= 25 km": n25,
            "Competitor <= 50 km": n50,
            "Dettaglio <= 10 km": _formatta_dettaglio(e10),
            "Dettaglio <= 25 km": _formatta_dettaglio(e25),
            "Dettaglio <= 50 km": _formatta_dettaglio(e50),
            "Dist. Minima (km)": round(dist_min, 2),
            "Competitor Più Vicino": comp_min["insegna"],
            "Città Competitor": comp_min["citta"],
            "pv_lat": pv_lat,
            "pv_lon": pv_lon,
            "comp_lat": float(comp_min["lat"]),
            "comp_lon": float(comp_min["lon"]),
        })

    return (
        pd.DataFrame(righe)
        .sort_values(by=["Score Pressione", "Dist. Minima (km)"], ascending=[False, True])
        .reset_index(drop=True)
    )


def _filtro_compatto(label: str, opzioni: list[str], key_prefix: str, compatto: bool) -> list[str]:
    state_key = f"{key_prefix}_sel"
    if state_key not in st.session_state or not set(st.session_state[state_key]).issubset(set(opzioni)):
        st.session_state[state_key] = list(opzioni)

    attuali = [x for x in st.session_state[state_key] if x in opzioni]
    tutto_sel = len(opzioni) > 0 and len(attuali) == len(opzioni)

    if compatto and tutto_sel:
        st.caption(f"**{label}:** Tutte ({len(opzioni)}/{len(opzioni)})")
        with st.expander(f"Modifica {label.lower()}", expanded=False):
            scelta = st.multiselect(label, opzioni, default=attuali, key=f"{key_prefix}_exp", label_visibility="collapsed")
            st.session_state[state_key] = scelta
            return scelta

    scelta = st.multiselect(label, opzioni, default=attuali, key=f"{key_prefix}_ms")
    st.session_state[state_key] = scelta
    return scelta


@st.cache_data
def carica_dati(path_str: str, file_hash: str) -> pd.DataFrame:
    path = Path(path_str)
    if not path.exists():
        return pd.DataFrame(columns=COLONNE_ATTESE)

    df = pd.read_csv(path, header=None, names=COLONNE_ATTESE, usecols=range(8), on_bad_lines="skip")
    if not df.empty and str(df.iloc[0]["insegna"]).strip().lower() == "insegna":
        df = df.iloc[1:].reset_index(drop=True)

    for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    return df.dropna(subset=["lat", "lon"]).reset_index(drop=True)


df = carica_dati(str(CSV_PATH), _hash_file(CSV_PATH))
st.title("Mappa Sedi & Pressione Competitiva")

if df.empty:
    st.error("Nessun dato valido trovato in punti_vendita.csv.")
    st.stop()

st.caption(f"Sedi caricate: {len(df)} | Tipi: {df['tipo'].value_counts().to_dict()}")

st.sidebar.header("Filtri Mappa")
c_top1, c_top2 = st.sidebar.columns(2)
with c_top1:
    compatto = st.checkbox("Compatto", value=True)
with c_top2:
    if st.button("Reset", use_container_width=True):
        for k in ["reg_sel", "prov_sel", "tipo_sel", "ins_sel"]:
            st.session_state.pop(k, None)
        st.rerun()

regioni = sorted(r for r in df["regione"].unique() if r)
regioni_sel = _filtro_compatto("Regione", regioni, "reg", compatto)
df1 =
