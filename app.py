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


def fmt_raggio(items: list) -> str:
    return "Nessuno" if not items else ", ".join(f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in items)


def calcola_pressione(df_pv: pd.DataFrame, df_comp: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()
    rows = []
    for _, pv in df_pv.iterrows():
        plat, plon = float(pv["lat"]), float(pv["lon"])
        dists = sorted(((haversine_km(plat, plon, float(c["lat"]), float(c["lon"])), c) for _, c in df_comp.iterrows()), key=lambda x: x[0])
        dmin, cmin = dists[0]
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
            "Città Competitor": cmin["citta"], "pv_lat": plat, "pv_lon": plon,
            "comp_lat": float(cmin["lat"]), "comp_lon": float(cmin["lon"]),
        })
    return pd.DataFrame(rows).sort_values(["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]).reset_index(drop=True)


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

with st.sidebar.expander("Opzioni Pressione & Linee", expanded=False):
    fasce_sel = st.multiselect("Fascia Pressione PV", ["Alta Pressione", "Media Pressione", "Bassa Pressione"], default=["Alta Pressione", "Media Pressione", "Bassa Pressione"])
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
st.subheader(f"Dettaglio Competitor — {reg_attiva}")
if df_comp_area.empty:
    st.info("Nessun competitor nel perimetro selezionato.")
else:
    riep = df_comp_area.groupby("insegna", as_index=False).agg(Sedi=("citta", "count"), Province=("provincia", lambda s: ", ".join(sorted(set(p for p in s if p)))), Città=("citta", lambda s: ", ".join(sorted(set(c for c in s if c))))).sort_values(["Sedi", "insegna"], ascending=[False, True])
    st.dataframe(riep, use_container_width=True, hide_index=True)
    with st.expander(f"Elenco sedi competitor ({len(df_comp_area)})", expanded=False):
        st.dataframe(df_comp_area[["insegna", "provincia", "citta", "indirizzo"]].sort_values(["insegna", "provincia", "citta"]), use_container_width=True, hide_index=True)

df_pv = df_flt[df_flt["insegna"].str.lower().str.contains("mondo convenienza") & df_flt["tipo"].str.lower().str.contains("punto vendita")]
df_p_all = calcola
