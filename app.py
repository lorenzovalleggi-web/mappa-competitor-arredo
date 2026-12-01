import hashlib
import math
from pathlib import Path
import folium
import pandas as pd
import streamlit as st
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
    "altro_comp": ("Altri Competitor", "lightgreen", "store", "#65a30d", "Competitor"),
    "altro": ("Altre Sedi", "gray", "map-marker", "#4b5563", "Altro"),
}

COLORI_DINAMICI = [
    ("blue", "#2563eb"),
    ("cadetblue", "#0891b2"),
    ("darkgreen", "#15803d"),
    ("lightgreen", "#65a30d"),
    ("orange", "#ea580c"),
    ("darkpurple", "#6d28d9"),
    ("pink", "#db2777"),
    ("beige", "#b45309"),
    ("lightblue", "#0284c7"),
    ("gray", "#4b5563"),
]


def stile_sede(insegna: str, tipo: str) -> dict:
    ins, tp = str(insegna).strip().lower(), str(tipo).strip().lower()
    if "magazzino" in tp:
        k = "mondo_mag"
    elif "mondo convenienza" in ins:
        k = "mondo_pv"
    elif "ikea" in ins:
        k = "ikea"
    elif "conforama" in ins:
        k = "conforama"
    elif "maisons du monde" in ins:
        k = "maisons"
    elif "jysk" in ins:
        k = "jysk"
    elif "poltronesof" in ins:
        k = "poltronesofa"
    elif "dondi" in ins:
        k = "dondi"
    elif "chateau" in ins:
        k = "chateau"
    elif "divani" in ins:
        k = "divani"
    elif "perdormire" in ins:
        k = "perdormire"
    elif "competitor" in tp:
        k = "altro_comp"
    else:
        k = "altro"

    et, col, ic, hx, gr = STILI[k]
    if k in ("altro_comp", "altro") and str(insegna).strip():
        nome_pulito = str(insegna).strip()
        et = nome_pulito
        idx = int(hashlib.md5(nome_pulito.lower().encode("utf-8")).hexdigest(), 16) % len(COLORI_DINAMICI)
        col, hx = COLORI_DINAMICI[idx]

    return {"etichetta": et, "colore": col, "icona": ic, "hex": hx, "gruppo": gr}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def fmt_raggio(items: list[tuple[float, pd.Series]]) -> str:
    return "Nessuno" if not items else ", ".join(f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in items)


def calcola_pressione(df_pv: pd.DataFrame, df_comp: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()
    rows = []
    for _, pv in df_pv.iterrows():
        plat, plon = float(pv["lat"]), float(pv["lon"])
        dists = sorted(
            ((haversine_km(plat, plon, float(c["lat"]), float(c["lon"])), c) for _, c in df_comp.iterrows()),
            key=lambda x: x[0],
        )
        dmin, cmin = dists[0]
        e10 = [(d, c) for d, c in dists if d <= 10.0]
        e25 = [(d, c) for d, c in dists if d <= 25.0]
        e50 = [(d, c) for d, c in dists if d <= 50.0]
        n10, n25, n50 = len(e10), len(e25), len(e50)
        peso = n10 * 35.0 + max(0, n25 - n10) * 18.0 + max(0, n50 - n25) * 8.0
        bonus = max(0.0, (50.0 - min(dmin, 50.0)) / 50.0) * 25.0
        score = min(100.0, round(peso + bonus, 1))
        fascia = "Alta Pressione" if score >= 60.0 else ("Media Pressione" if score >= 30.0 else "Bassa Pressione")
        rows.append({
            "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}",
            "Regione": pv["regione"],
            "Provincia": pv["provincia"],
            "Città PV": pv["citta"],
            "Score Pressione": score,
            "Fascia Pressione": fascia,
            "Competitor <= 10 km": n10,
            "Competitor <= 25 km": n25,
            "Competitor <= 50 km": n50,
            "Dettaglio <= 10 km": fmt_raggio(e10),
            "Dettaglio <= 25 km": fmt_raggio(e25),
            "Dettaglio <= 50 km": fmt_raggio(e50),
            "Dist. Minima (km)": round(dmin, 2),
            "Competitor Più Vicino": cmin["insegna"],
            "Città Competitor": cmin["citta"],
            "pv_lat": plat,
            "pv_lon": plon,
            "comp_lat": float(cmin["lat"]),
            "comp_lon": float(cmin["lon"]),
        })
    return pd.DataFrame(rows).sort_values(by=["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]).reset_index(drop=True)


def filtro_multiselect(label: str, opts: list[str], key: str) -> list[str]:
    if not opts:
        return []
    if key not in st.session_state:
        st.session_state[key] = list(opts)
    else:
        st.session_state[key] = [x for x in st.session_state[key] if x in opts]
        if not st.session_state[key]:
            st.session_state[key] = list(opts)
    return st.multiselect(label, options=opts, key=key)


@st.cache_data
def load_csv(p_str: str, h: str) -> tuple[pd.DataFrame, int]:
    p = Path(p_str)
    if not p.exists():
        return pd.DataFrame(columns=COLONNE), 0
    raw = pd.read_csv(p, header=None, names=COLONNE, usecols=range(8), on_bad_lines="skip")
    if not raw.empty and str(raw.iloc[0]["insegna"]).strip().lower() == "insegna":
        raw = raw.iloc[1:].reset_index(drop=True)
    totale_letto = len(raw)

    for col in ["insegna", "tipo", "regione", "citta", "indirizzo"]:
        raw[col] = raw[col].fillna("").astype(str).str.strip()
    raw["regione"] = raw["regione"].str.title()
    raw["provincia"] = raw["provincia"].fillna("").astype(str).str.strip().str.upper()

    raw["lat"] = pd.to_numeric(raw["lat"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    raw["lon"] = pd.to_numeric(raw["lon"].astype(str).str.replace(",", ".", regex=False), errors="coerce")

    pulito = raw.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    scartate = totale_letto - len(pulito)
    return pulito, scartate


h_val = hashlib.md5(CSV_PATH.read_bytes()).hexdigest() if CSV_PATH.exists() else "missing"
df, righe_scartate = load_csv(str(CSV_PATH), h_val)

st.title("Mappa Sedi & Pressione Competitiva")
if df.empty:
    st.error("Nessun dato valido in punti_vendita.csv.")
    st.stop()

if righe_scartate > 0:
    st.warning(f"Attenzione: {righe_scartate} righe del CSV sono state ignorate per coordinate non valide.")

regioni_list = sorted(r for r in df["regione"].unique() if r)
opzioni_regioni = ["Tutte le regioni"] + regioni_list

st.sidebar.header("Seleziona Regione")
reg_attiva = st.sidebar.selectbox(
    "Regione",
    options=opzioni_regioni,
    index=0,
    key="reg_selectbox",
)

if st.sidebar.button("Mostra Tutta Italia / Reset filtri", use_container_width=True):
    for k in ["prov_ms_key", "tipo_ms_key", "ins_ms_key"]:
        st.session_state.pop(k, None)
    st.rerun()

st.sidebar.divider()
st.sidebar.header("Filtri di Dettaglio")

df1 = df if reg_attiva == "Tutte le regioni" else df[df["regione"] == reg_attiva]
province_sel = filtro_multiselect("Provincia", sorted(p for p in df1["provincia"].unique() if p), "prov_ms_key")
df2 = df1[df1["provincia"].isin(province_sel)] if province_sel else df1.iloc[0:0]

tipi_sel = filtro_multiselect("Tipo sede", sorted(t for t in df2["tipo"].unique() if t), "tipo_ms_key")
df3 = df2[df2["tipo"].isin(tipi_sel)] if tipi_sel else df2.iloc[0:0]

insegne_sel = filtro_multiselect("Insegna", sorted(i for i in df3["insegna"].unique() if i), "ins_ms_key")
df_flt = df3[df3["insegna"].isin(insegne_sel)] if insegne_sel else df3.iloc[0:0]

st.sidebar.divider()
fasce_sel = st.sidebar.multiselect(
    "Fascia Pressione PV",
    ["Alta Pressione", "Media Pressione", "Bassa Pressione"],
    default=["Alta Pressione", "Media Pressione", "Bassa Pressione"],
)
with st.sidebar.expander("Opzioni linee & confronto", expanded=False):
    raggio_max = st.slider("Raggio soglia linee (km)", 5, 200, 50, 5)
    mostra_linee = st.checkbox("Mostra linee PV -> 1° Competitor", value=True)
    confronto_naz = st.checkbox("Confronta con tutti i competitor del CSV", value=(reg_attiva == "Tutte le regioni"))

st.caption(f"Area attiva: **{reg_attiva}** | Sedi valide caricate: **{len(df)}**")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Sedi visibili", len(df_flt))
k2.metric("Punti Vendita", int(df_flt["tipo"].str.lower().str.contains("punto vendita").sum()))
k3.metric("Magazzini", int(df_flt["tipo"].str.lower().str.contains("magazzino").sum()))
k4.metric("Competitor", int(df_flt["tipo"].str.lower().str.contains("competitor").sum()))

df_comp_area = df_flt[df_flt["tipo"].str.lower().str.contains("competitor")]
st.subheader(f"Dettaglio Competitor — {reg_attiva}")
if df_comp_area.empty:
    st.info("Nessun competitor nel perimetro selezionato.")
else:
    riep = (
        df_comp_area.groupby("insegna", as_index=False)
        .agg(
            Sedi=("citta", "count"),
            Province=("provincia", lambda s: ", ".join(sorted(set(p for p in s if p)))),
            Città=("citta", lambda s: ", ".join(sorted(set(c for c in s if c)))),
        )
        .sort_values(by=["Sedi", "insegna"], ascending=[False, True])
    )
    st.dataframe(riep, use_container_width=True, hide_index
