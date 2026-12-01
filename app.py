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
    "chateau": ("Chateau d'Ax", "beige", "couch", "#b45309", "Competitor"),
    "divani": ("Divani & Divani", "darkpurple", "couch", "#6d28d9", "Competitor"),
    "perdormire": ("Perdormire", "lightblue", "bed", "#0284c7", "Competitor"),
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
    elif "chateau" in ins:
        chiave = "chateau"
    elif "divani" in ins:
        chiave = "divani"
    elif "perdormire" in ins:
        chiave = "perdormire"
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

if "regione_attiva" not in st.session_state:
    st.session_state["regione_attiva"] = "Tutte le regioni"

regioni_disponibili = sorted(r for r in df["regione"].unique() if r)
opzioni_regioni = ["Tutte le regioni"] + regioni_disponibili

st.sidebar.header("Navigazione per Regione")
for opz in opzioni_regioni:
    n_sedi = len(df) if opz == "Tutte le regioni" else int((df["regione"] == opz).sum())
    n_comp_reg = (
        int(df["tipo"].str.lower().str.contains("competitor").sum())
        if opz == "Tutte le regioni"
        else int(((df["regione"] == opz) & df["tipo"].str.lower().str.contains("competitor")).sum())
    )
    attiva = st.session_state["regione_attiva"] == opz
    etichetta_btn = f"{'▶ ' if attiva else ''}{opz} · {n_sedi} sedi ({n_comp_reg} comp)"
    if st.sidebar.button(
        etichetta_btn,
        key=f"btn_reg_{opz}",
        use_container_width=True,
        type="primary" if attiva else "secondary",
    ):
        st.session_state["regione_attiva"] = opz
        st.session_state.pop("prov_sel", None)
        st.session_state.pop("tipo_sel", None)
        st.session_state.pop("ins_sel", None)
        st.rerun()

regione_attiva = st.session_state["regione_attiva"]

st.sidebar.divider()
st.sidebar.header("Filtri di Dettaglio")
c_top1, c_top2 = st.sidebar.columns(2)
with c_top1:
    compatto = st.checkbox("Compatto", value=True)
with c_top2:
    if st.button("Reset", use_container_width=True):
        st.session_state["regione_attiva"] = "Tutte le regioni"
        for k in ["prov_sel", "tipo_sel", "ins_sel"]:
            st.session_state.pop(k, None)
        st.rerun()

df1 = df if regione_attiva == "Tutte le regioni" else df[df["regione"] == regione_attiva]

province = sorted(p for p in df1["provincia"].unique() if p)
province_sel = _filtro_compatto("Provincia", province, "prov", compatto)
df2 = df1[df1["provincia"].isin(province_sel)] if province_sel else df1.iloc[0:0]

tipi = sorted(t for t in df2["tipo"].unique() if t)
tipi_sel = _filtro_compatto("Tipo sede", tipi, "tipo", compatto)
df3 = df2[df2["tipo"].isin(tipi_sel)] if tipi_sel else df2.iloc[0:0]

insegne = sorted(i for i in df3["insegna"].unique() if i)
insegne_sel = _filtro_compatto("Insegna / Brand", insegne, "ins", compatto)
df_filtrato = df3[df3["insegna"].isin(insegne_sel)] if insegne_sel else df3.iloc[0:0]

st.sidebar.divider()
st.sidebar.header("Pressione Competitiva")
fasce_disp = ["Alta Pressione", "Media Pressione", "Bassa Pressione"]
fasce_sel = st.sidebar.multiselect("Fascia Pressione PV", fasce_disp, default=fasce_disp)

default_confronto_naz = regione_attiva == "Tutte le regioni"
with st.sidebar.expander("Opzioni linee & confronto", expanded=False):
    raggio_max_km = st.slider("Raggio soglia linee (km)", 5, 200, 50, 5)
    mostra_linee = st.checkbox("Mostra linee PV -> 1° Competitor", value=True)
    confronto_naz = st.checkbox(
        "Confronta con tutti i competitor del CSV",
        value=default_confronto_naz,
    )

st.caption(f"Perimetro attivo: **{regione_attiva}** | Sedi caricate nel CSV: {len(df)}")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Sedi visibili", len(df_filtrato))
m2.metric("Punti Vendita", int(df_filtrato["tipo"].str.lower().str.contains("punto vendita").sum()))
m3.metric("Magazzini", int(df_filtrato["tipo"].str.lower().str.contains("magazzino").sum()))
m4.metric("Competitor", int(df_filtrato["tipo"].str.lower().str.contains("competitor").sum()))

df_pv = df_filtrato[
    df_filtrato["insegna"].str.lower().str.contains("mondo convenienza")
    & df_filtrato["tipo"].str.lower().str.contains("punto vendita")
]
df_comp = (
    df[df["tipo"].str.lower().str.contains("competitor")]
    if confronto_naz
    else df_filtrato[df_filtrato["tipo"].str.lower().str.contains("competitor")]
)

df_press_all = calcola_pressione_competitiva(df_pv, df_comp)
df_press = (
    df_press_all[df_press_all["Fascia Pressione"].isin(fasce_sel)].reset_index(drop=True)
    if not df_press_all.empty
    else df_press_all
)

# Dettaglio Competitor nella regione / perimetro selezionato
df_comp_area = df_filtrato[df_filtrato["tipo"].str.lower().str.contains("competitor")]
st.subheader(f"Dettaglio Competitor — {regione_attiva}")
if df_comp_area.empty:
    st.info("Nessun competitor visibile nel perimetro selezionato.")
else:
    riepilogo_brand = (
        df_comp_area.groupby("insegna", as_index=False)
        .agg(
            Sedi=("citta", "count"),
            Province=("provincia", lambda s: ", ".join(sorted(set(p for p in s if p)))),
            Città=("citta", lambda s: ", ".join(sorted(set(c for c in s if c)))),
        )
        .sort_values(by=["Sedi", "insegna"], ascending=[False, True])
        .reset_index(drop=True)
    )
    st.dataframe(riepilogo_brand, use_container_width=True, hide_index=True)
    with st.expander(f"Elenco puntuale sedi competitor ({len(df_comp_area)})", expanded=False):
        st.dataframe(
            df_comp_area[["insegna", "provincia", "citta", "indirizzo"]].sort_values(["insegna", "provincia", "citta"]),
            use_container_width=True,
            hide_index=True,
        )

if not df_press_all.empty:
    n_crit = int((df_press_all["Fascia Pressione"] == "Alta Pressione").sum())
    s_med = round(float(df_press["Score Pressione"].mean()), 1) if not df_press.empty else 0.0
    d_med = round(float(df_press["Dist. Min
