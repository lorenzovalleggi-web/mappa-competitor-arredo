import hashlib
import math
import time
from pathlib import Path
import folium
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Sedi & Competitor", layout="wide")
CSV_PATH = Path("punti_vendita.csv")
COLONNE = [
    "insegna",
    "tipo",
    "regione",
    "provincia",
    "citta",
    "indirizzo",
    "lat",
    "lon",
]
        engine="python",
        on_bad_lines="skip",
        encoding="utf-8",
        encoding_errors="replace",
    )
    has_header = not raw.empty and str(raw.iloc[0]["insegna"]).strip().lower() == "insegna"
    if has_header:
        raw = raw.iloc[1:].reset_index(drop=True)

    for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
        raw[col] = raw[col].fillna("").astype(str).str.strip()

    lat_num = pd.to_numeric(raw["lat"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    lon_num = pd.to_numeric(raw["lon"].astype(str).str.replace(",", ".", regex=False), errors="coerce")

    headers = {"User-Agent": "MappaCompetitorArredo/1.3 (geocoding-streamlit)"}
    cache = {}
    trovate = 0
    fallite = 0

    for idx, row in raw.iterrows():
        if pd.notna(lat_num.iloc[idx]) and pd.notna(lon_num.iloc[idx]):
            continue

        chiave = (row["indirizzo"].lower(), row["citta"].lower(), row["provincia"].upper())
        if chiave not in cache:
            lat, lon = None, None
            queries = []
            if row["indirizzo"]:
                queries.append(f"{row['indirizzo']}, {row['citta']}, {row['provincia']}, Italia")
            if row["citta"]:
                queries.append(f"{row['citta']}, {row['provincia']}, {row['regione']}, Italia")

            for q in queries:
                try:
                    r = requests.get(
                        "https://nominatim.openstreetmap.org/search",
                        params={"q": q, "format": "json", "limit": 1, "countrycodes": "it"},
                        headers=headers,
                        timeout=12,
                    )
                    r.raise_for_status()
                    data = r.json()
                    time.sleep(1.1)
                    if data:
                        lat, lon = float(data[0]["lat"]), float(data[0]["lon"])
                        break
                except Exception:
                    time.sleep(1.1)
            cache[chiave] = (lat, lon)

        lat, lon = cache[chiave]
        if lat is not None and lon is not None:
            raw.at[idx, "lat"] = round(lat, 6)
            raw.at[idx, "lon"] = round(lon, 6)
            trovate += 1
        else:
            fallite += 1

    raw[COLONNE].to_csv(csv_path, index=False)
    return trovate, fallite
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
COLONNE = [
    "insegna",
    "tipo",
    "regione",
    "provincia",
    "citta",
    "indirizzo",
    "lat",
    "lon",
]

STILI = {
    "mondo_pv": ("Mondo Convenienza (PV)", "red", "home", "#dc2626", "Nostra Rete"),
    "mondo_mag": ("Mondo Convenienza (Magazzino)", "darkblue", "industry", "#1e3a8a", "Nostra Rete"),
    "ikea": ("IKEA", "orange", "shopping-bag", "#ea580c", "Competitor"),
    "conforama": ("Conforama", "green", "shopping-cart", "#16a34a", "Competitor"),
    "maisons": ("Maisons du Monde", "cadetblue", "couch", "#0e7490", "Competitor"),
    "jysk": ("JYSK", "purple", "tag", "#7e22ce", "Competitor"),
    "poltronesofa": ("poltronesofà", "pink", "chair", "#db2777", "Competitor"),
    "dondi": ("Dondi Salotti", "darkgreen", "sofa", "#15803d", "Competitor"),
    "chateau": ("Chateau d'Ax", "beige", "couch", "#b45309", "Competitor"),
    "divani": ("Divani & Divani", "darkpurple", "couch", "#6d28d9", "Competitor"),
    "perdormire": ("Perdormire", "lightblue", "bed", "#0284c7", "Competitor"),
    "scavolini": ("Scavolini Store", "darkred", "kitchen-set", "#991b1b", "Competitor"),
    "veneta": ("Veneta Cucine", "green", "utensils", "#15803d", "Competitor"),
    "lago": ("LAGO Store", "cadetblue", "cube", "#0369a1", "Competitor"),
    "natuzzi": ("Natuzzi Italia", "purple", "couch", "#6b21a8", "Competitor"),
    "febal": ("Febal Casa", "orange", "home", "#c2410c", "Competitor"),
    "eminflex": ("Eminflex", "lightblue", "bed", "#0369a1", "Competitor"),
}

PALETTE = [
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
    ins = str(insegna).strip().lower()
    tp = str(tipo).strip().lower()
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
    elif "scavolini" in ins:
        k = "scavolini"
    elif "veneta cucine" in ins:
        k = "veneta"
    elif "lago" in ins:
        k = "lago"
    elif "natuzzi" in ins:
        k = "natuzzi"
    elif "febal" in ins:
        k = "febal"
    elif "eminflex" in ins:
        k = "eminflex"
    else:
        k = ""

    if k:
        et, col, ic, hx, gr = STILI[k]
        return {"etichetta": et, "colore": col, "icona": ic, "hex": hx, "gruppo": gr}

    nome = str(insegna).strip() or "Altro"
    gr = "Competitor" if "competitor" in tp else "Altro"
    digest = hashlib.md5(nome.lower().encode()).hexdigest()
    idx = int(digest, 16) % len(PALETTE)
    col, hx = PALETTE[idx]
    icona = "store" if gr == "Competitor" else "map-marker"
    return {"etichetta": nome, "colore": col, "icona": icona, "hex": hx, "gruppo": gr}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    term_lat = math.sin(dp / 2) ** 2
    term_lon = math.cos(p1) * math.cos(p2) * (math.sin(dl / 2) ** 2)
    a = term_lat + term_lon
    return 6371.0 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def piu_vicino(lat: float, lon: float, df_target: pd.DataFrame) -> tuple:
    if df_target.empty:
        return None, None
    coppie = [
        (haversine_km(lat, lon, float(r["lat"]), float(r["lon"])), r)
        for _, r in df_target.iterrows()
    ]
    return min(coppie, key=lambda x: x[0])


def fmt_raggio(items: list) -> str:
    if not items:
        return "Nessuno"
    return ", ".join(
        f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in items
    )


def calcola_pressione(
    df_pv: pd.DataFrame, df_comp: pd.DataFrame, df_mag: pd.DataFrame
) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()
    rows = []
    for _, pv in df_pv.iterrows():
        plat = float(pv["lat"])
        plon = float(pv["lon"])
        coppie = [
            (haversine_km(plat, plon, float(c["lat"]), float(c["lon"])), c)
            for _, c in df_comp.iterrows()
        ]
        dists = sorted(coppie, key=lambda x: x[0])
        dmin, cmin = dists[0]
        dmag, cmag = piu_vicino(plat, plon, df_mag)
        e10 = [x for x in dists if x[0] <= 10]
        e25 = [x for x in dists if x[0] <= 25]
        e50 = [x for x in dists if x[0] <= 50]
        n10 = len(e10)
        n25 = len(e25)
        n50 = len(e50)
        b_10 = n10 * 35
        b_25 = max(0, n25 - n10) * 18
        b_50 = max(0, n50 - n25) * 8
        p_vic = max(0.0, (50 - min(dmin, 50)) / 50) * 25
        tot_raw = b_10 + b_25 + b_50 + p_vic
        score = min(100.0, round(tot_raw, 1))
        if score >= 60:
            fascia = "Alta Pressione"
        elif score >= 30:
            fascia = "Media Pressione"
        else:
            fascia = "Bassa Pressione"
        mag_str = (
            f"{cmag['citta']} ({cmag['provincia']})"
            if cmag is not None
            else "N/D"
        )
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
            "Magazzino MC Più Vicino": mag_str,
            "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
            "pv_lat": plat,
            "pv_lon": plon,
            "comp_lat": float(cmin["lat"]),
            "comp_lon": float(cmin["lon"]),
        })
    return (
        pd.DataFrame(rows)
        .sort_values(
            ["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]
        )
        .reset_index(drop=True)
    )


def calcola_spazi_bianchi(
    df_comp: pd.DataFrame,
    df_pv_all: pd.DataFrame,
    df_mag_all: pd.DataFrame,
    soglia_km: int,
) -> pd.DataFrame:
    if df_comp.empty or df_pv_all.empty:
        return pd.DataFrame()
    rows = []
    for _, c in df_comp.iterrows():
        clat = float(c["lat"])
        clon = float(c["lon"])
        dpv, pv_vic = piu_vicino(clat, clon, df_pv_all)
        if dpv is not None and dpv >= soglia_km:
            dmag, mag_vic = piu_vicino(clat, clon, df_mag_all)
            if dmag is not None and dmag <= 50:
                fatt = "Alta (Magazzino <= 50 km)"
            elif dmag is not None and dmag <= 100:
                fatt = "Media (Magazzino <= 100 km)"
            else:
                fatt = "Da valutare (Magazzino > 100 km)"
            pv_rif = (
                f"{pv_vic['citta']} ({pv_vic['provincia']})"
                if pv_vic is not None
                else "N/D"
            )
            mag_rif = (
                f"{mag_vic['citta']} ({mag_vic['provincia']})"
                if mag_vic is not None
                else "N/D"
            )
            rows.append({
                "Regione": c["regione"],
                "Provincia": c["provincia"],
                "Città Competitor": c["citta"],
                "Insegna Competitor": c["insegna"],
                "Dist. PV MC Più Vicino (km)": round(dpv, 1),
                "PV MC di Riferimento": pv_rif,
                "Dist. Magazzino MC (km)": (
                    round(dmag, 1) if dmag is not None else None
                ),
                "Magazzino MC di Riferimento": mag_rif,
                "Fattibilità Logistica": fatt,
            })
    if not rows:
        return pd.DataFrame()
    return (
        pd.DataFrame(rows)
        .sort_values(
            ["Dist. PV MC Più Vicino (km)", "Dist. Magazzino MC (km)"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )


def analizza_vuoto_regione(
    regione: str,
    df_reg: pd.DataFrame,
    df_pv_all: pd.DataFrame,
    df_mag_all: pd.DataFrame,
    soglia_km: float,
    max_raggio_km: float = 120.0,
) -> dict:
    m_mc = df_reg["insegna"].str.lower().str.contains("mondo convenienza")
    m_pv = df_reg["tipo"].str.lower().str.contains("punto vendita")
    m_mag = df_reg["tipo"].str.lower().str.contains("magazzino")
    m_comp = df_reg["tipo"].str.lower().str.contains("competitor")

    pv_reg = df_reg[m_mc & m_pv]
    mag_reg = df_reg[m_mc & m_mag]
    comp_reg = df_reg[m_comp]

    lat_ref = float(df_reg["lat"].mean()) if not df_reg.empty else 41.9
    lon_ref = float(df_reg["lon"].mean()) if not df_reg.empty else 12.5
    d_pv_reg, pv_vic_reg = piu_vicino(lat_ref, lon_ref, df_pv_all)
    d_mag_reg, mag_vic_reg = piu_vicino(lat_ref, lon_ref, df_mag_all)

    scoperti = []
    for _, c in comp_reg.iterrows():
        clat = float(c["lat"])
        clon = float(c["lon"])
        dpv, pv_v = piu_vicino(clat, clon, df_pv_all)
        dmag, mag_v = piu_vicino(clat, clon, df_mag_all)
        if dpv is not None and dpv >= soglia_km:
            scoperti.append({
                "Provincia": c["provincia"],
                "Città": c["citta"],
                "Insegna": c["insegna"],
                "Indirizzo": c["indirizzo"],
                "Dist. PV MC (km)": round(dpv, 1),
                "PV MC Rif.": (
                    f"{pv_v['citta']} ({pv_v['provincia']})"
                    if pv_v is not None
                    else "N/D"
                ),
                "Dist. Magazzino (km)": (
                    round(dmag, 1) if dmag is not None else None
                ),
                "Magazzino Rif.": (
                    f"{mag_v['citta']} ({mag_v['provincia']})"
                    if mag_v is not None
                    else "N/D"
                ),
            })
    df_scoperti = (
        pd.DataFrame(scoperti)
        .sort_values(
            ["Dist. PV MC (km)", "Dist. Magazzino (km)"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
        if scoperti
        else pd.DataFrame()
    )

    prov_rows = []
    for prov, grp in df_reg.groupby("provincia", dropna=False):
        if not prov:
            continue
        plat = float(grp["lat"].mean())
        plon = float(grp["lon"].mean())
        dp, pv_p = piu_vicino(plat, plon, df_pv_all)
        dm, mag_p = piu_vicino(plat, plon, df_mag_all)
        g_mc = grp["insegna"].str.lower().str.contains("mondo convenienza")
        g_pv = grp["tipo"].str.lower().str.contains("punto vendita")
        g_comp = grp["tipo"].str.lower().str.contains("competitor")
        n_c = int(g_comp.sum())
        n_p = int((g_mc & g_pv).sum())
        if dp is not None:
            ratio_pv = min(dp, max_raggio_km) / max_raggio_km
            cop_pv = max(0.0, min(100.0, (1.0 - ratio_pv) * 100.0))
        else:
            cop_pv = 0.0
        if dm is not None:
            ratio_mag = min(dm, max_raggio_km) / max_raggio_km
            cop_mag = max(0.0, min(100.0, (1.0 - ratio_mag) * 100.0))
        else:
            cop_mag = 0.0
        score = round(cop_pv * 0.65 + cop_mag * 0.35, 1)
        prov_rows.append({
            "Provincia": prov,
            "Copertura (0-100)": score,
            "PV MC in Prov.": n_p,
            "Competitor": n_c,
            "Dist. PV MC (km)": round(dp, 1) if dp is not None else None,
            "PV MC Rif.": (
                f"{pv_p['citta']} ({pv_p['provincia']})"
                if pv_p is not None
                else "N/D"
            ),
            "Dist. Magazzino (km)": (
                round(dm, 1) if dm is not None else None
            ),
            "Magazzino Rif.": (
                f"{mag_p['citta']} ({mag_p['provincia']})"
                if mag_p is not None
                else "N/D"
            ),
            "Fuori Soglia PV": bool(dp is not None and dp >= soglia_km),
        })
    df_prov = (
        pd.DataFrame(prov_rows)
        .sort_values(
            ["Copertura (0-100)", "Competitor", "Dist. Magazzino (km)"],
            ascending=[True, False, True],
        )
        .reset_index(drop=True)
        if prov_rows
        else pd.DataFrame()
    )

    return {
        "regione": regione,
        "n_pv_reg": len(pv_reg),
        "n_mag_reg": len(mag_reg),
        "n_comp_reg": len(comp_reg),
        "d_pv_reg": round(d_pv_reg, 1) if d_pv_reg is not None else None,
        "pv_vic_reg": (
            f"{pv_vic_reg['citta']} ({pv_vic_reg['provincia']})"
            if pv_vic_reg is not None
            else "N/D"
        ),
        "d_mag_reg": round(d_mag_reg, 1) if d_mag_reg is not None else None,
        "mag_vic_reg": (
            f"{mag_vic_reg['citta']} ({mag_vic_reg['provincia']})"
            if mag_vic_reg is not None
            else "N/D"
        ),
        "df_scoperti": df_scoperti,
        "df_prov": df_prov,
    }


@st.cache_data
def load_csv(p_str: str, h: str) -> tuple:
    p = Path(p_str)
    if not p.exists():
        return pd.DataFrame(columns=COLONNE), 0
    raw = pd.read_csv(
        p,
        header=None,
        names=COLONNE,
        usecols=range(8),
        on_bad_lines="skip",
    )
    if not raw.empty and str(raw.iloc[0]["insegna"]).strip().lower() == "insegna":
        raw = raw.iloc[1:].reset_index(drop=True)
    tot = len(raw)
    for col in ["insegna", "tipo", "regione", "citta", "indirizzo"]:
        raw[col] = raw[col].fillna("").astype(str).str.strip()
    raw["regione"] = raw["regione"].str.title()
    raw["provincia"] = (
        raw["provincia"].fillna("").astype(str).str.strip().str.upper()
    )
    lat_str = raw["lat"].astype(str).str.strip().str.replace(",", ".", regex=False)
    lon_str = raw["lon"].astype(str).str.strip().str.replace(",", ".", regex=False)
    raw["lat"] = pd.to_numeric(lat_str, errors="coerce")
    raw["lon"] = pd.to_numeric(lon_str, errors="coerce")

    ok = raw.dropna(subset=["lat", "lon"]).copy()
    valid_geo = (
        ok["lat"].between(-90.0, 90.0)
        & ok["lon"].between(-180.0, 180.0)
        & ~((ok["lat"] == 0.0) & (ok["lon"] == 0.0))
    )
    ok = ok[valid_geo].reset_index(drop=True)
    return ok, tot - len(ok)


h_val = hashlib.md5(CSV_PATH.read_bytes()).hexdigest() if CSV_PATH.exists() else "missing"
df, scartate = load_csv(str(CSV_PATH), h_val)
st.title("Mappa Sedi & Pressione Competitiva")

if df.empty:
    st.error("Nessun dato valido in punti_vendita.csv.")
    st.stop()
if scartate > 0:
    st.warning(
        f"Attenzione: {scartate} righe del CSV ignorate per coordinate non valide."
    )

regioni_disp = sorted(r for r in df["regione"].unique() if r)
opzioni_reg = ["Tutte le regioni"] + regioni_disp
if (
    "reg_attiva_state" not in st.session_state
    or st.session_state["reg_attiva_state"] not in opzioni_reg
):
    st.session_state["reg_attiva_state"] = "Tutte le regioni"


def _seleziona_regione(nuova_reg: str):
    st.session_state["reg_attiva_state"] = nuova_reg
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
        st.session_state.pop(k, None)


def _sync_reg_from_box():
    st.session_state["reg_attiva_state"] = st.session_state["reg_box"]
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
        st.session_state.pop(k, None)


with st.expander("Selettore rapido per singola regione", expanded=True):
    col_all, col_info = st.columns([1.4, 3.6])
    is_all = st.session_state["reg_attiva_state"] == "Tutte le regioni"
    label_all = f"{'▶ ' if is_all else ''}Tutte le regioni"
    if col_all.button(
        label_all,
        key="btn_reg_all",
        width="stretch",
        type="primary" if is_all else "secondary",
    ):
        _seleziona_regione("Tutte le regioni")
        st.rerun()
    col_info.caption(
        "Seleziona una regione per focalizzare mappa, KPI e vuoto di copertura locale."
    )

    n_cols_reg = 4
    for start_idx in range(0, len(regioni_disp), n_cols_reg):
        row_regs = regioni_disp[start_idx : start_idx + n_cols_reg]
        cols_r = st.columns(n_cols_reg)
        for idx_c, r_nome in enumerate(row_regs):
            attiva = st.session_state["reg_attiva_state"] == r_nome
            sub_r = df[df["regione"] == r_nome]
            n_comp_r = int(
                sub_r["tipo"].str.lower().str.contains("competitor").sum()
            )
            n_pv_r = int(
                (
                    sub_r["insegna"].str.lower().str.contains("mondo convenienza")
                    & sub_r["tipo"].str.lower().str.contains("punto vendita")
                ).sum()
            )
            badge_r = f"PV:{n_pv_r} · C:{n_comp_r}"
            btn_label = f"{'▶ ' if attiva else ''}{r_nome} ({badge_r})"
            if cols_r[idx_c].button(
                btn_label,
                key=f"btn_reg_{r_nome}",
                width="stretch",
                type="primary" if attiva else "secondary",
            ):
                _seleziona_regione(r_nome)
                st.rerun()

st.sidebar.header("Navigazione")
st.sidebar.selectbox(
    "Regione",
    opzioni_reg,
    index=opzioni_reg.index(st.session_state["reg_attiva_state"]),
    key="reg_box",
    on_change=_sync_reg_from_box,
)
reg_attiva = st.session_state["reg_attiva_state"]

if st.sidebar.button("Reset tutti i filtri", width="stretch"):
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand", "scroll_to_map"]:
        st.session_state.pop(k, None)
    st.session_state["reg_attiva_state"] = "Tutte le regioni"
    st.rerun()

df1 = df if reg_attiva == "Tutte le regioni" else df[df["regione"] == reg_attiva]

with st.sidebar.expander("Filtri avanzati (vuoto = mostra tutto)", expanded=False):
    prov_opts = sorted(p for p in df1["provincia"].unique() if p)
    prov_sel = st.multiselect(
        "Provincia", prov_opts, key="prov_k", placeholder="Tutte le province"
    )
    df2 = df1[df1["provincia"].isin(prov_sel)] if prov_sel else df1

    tipo_opts = sorted(t for t in df2["tipo"].unique() if t)
    tipo_sel = st.multiselect(
        "Tipo sede", tipo_opts, key="tipo_k", placeholder="Tutti i tipi"
    )
    df3 = df2[df2["tipo"].isin(tipo_sel)] if tipo_sel else df2

    ins_opts = sorted(i for i in df3["insegna"].unique() if i)
    ins_sel = st.multiselect(
        "Insegna", ins_opts, key="ins_k", placeholder="Tutte le insegne"
    )
    df_flt = df3[df3["insegna"].isin(ins_sel)] if ins_sel else df3

with st.sidebar.expander("Opzioni Pressione, Spazi Bianchi & Linee", expanded=False):
    fasce_sel = st.multiselect(
        "Fascia Pressione PV",
        ["Alta Pressione", "Media Pressione", "Bassa Pressione"],
        default=["Alta Pressione", "Media Pressione", "Bassa Pressione"],
    )
    soglia_ws = st.slider(
        "Soglia Spazio Bianco (distanza min da PV MC in km)", 15, 100, 30, 5
    )
    raggio_max = st.slider("Raggio soglia linee (km)", 5, 200, 50, 5)
    mostra_linee = st.checkbox("Mostra linee PV -> 1° Competitor", value=True)
    confronto_naz = st.checkbox(
        "Confronta con tutti i competitor del CSV",
        value=(reg_attiva == "Tutte le regioni"),
    )

filtri_attivi = []
if prov_sel:
    filtri_attivi.append(f"Prov: {', '.join(prov_sel)}")
if tipo_sel:
    filtri_attivi.append(f"Tipo: {', '.join(tipo_sel)}")
if ins_sel:
    filtri_attivi.append(f"Insegna: {', '.join(ins_sel)}")
st.caption(
    f"Area: **{reg_attiva}** | Sedi caricate: **{len(df)}**"
    + (f" | Filtri: {' · '.join(filtri_attivi)}" if filtri_attivi else "")
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Sedi visibili", len(df_flt))
k2.metric(
    "Punti Vendita",
    int(df_flt["tipo"].str.lower().str.contains("punto vendita").sum()),
)
k3.metric(
    "Magazzini",
    int(df_flt["tipo"].str.lower().str.contains("magazzino").sum()),
)
k4.metric(
    "Competitor",
    int(df_flt["tipo"].str.lower().str.contains("competitor").sum()),
)

df_comp_all = df[df["tipo"].str.lower().str.contains("competitor")]
df_comp_area = df_flt[df_flt["tipo"].str.lower().str.contains("competitor")]
m_all_mc = df["insegna"].str.lower().str.contains("mondo convenienza")
df_pv_all_mc = df[m_all_mc & df["tipo"].str.lower().str.contains("punto vendita")]
df_mag_all_mc = df[m_all_mc & df["tipo"].str.lower().str.contains("magazzino")]
m_flt_mc = df_flt["insegna"].str.lower().str.contains("mondo convenienza")
df_pv = df_flt[m_flt_mc & df_flt["tipo"].str.lower().str.contains("punto vendita")]

df_p_all = calcola_pressione(
    df_pv, df_comp_all if confronto_naz else df_comp_area, df_mag_all_mc
)
df_p = (
    df_p_all[df_p_all["Fascia Pressione"].isin(fasce_sel)].reset_index(drop=True)
    if not df_p_all.empty
    else df_p_all
)
df_ws = calcola_spazi_bianchi(df_comp_area, df_pv_all_mc, df_mag_all_mc, soglia_ws)

if reg_attiva != "Tutte le regioni":
    vuoto_info = analizza_vuoto_regione(
        reg_attiva, df1, df_pv_all_mc, df_mag_all_mc, soglia_ws
    )
    with st.expander(
        f"Vuoto di Copertura & Competitor Scoperti — {reg_attiva}", expanded=True
    ):
        v1, v2, v3, v4 = st.columns(4)
        v1.metric(
            "Presidio MC in Regione",
            f"{vuoto_info['n_pv_reg']} PV / {vuoto_info['n_mag_reg']} Mag.",
        )
        v2.metric(
            "PV MC più vicino",
            (
                f"{vuoto_info['d_pv_reg']} km"
                if vuoto_info["d_pv_reg"] is not None
                else "N/D"
            ),
            vuoto_info["pv_vic_reg"],
        )
        v3.metric(
            "Magazzino MC più vicino",
            (
                f"{vuoto_info['d_mag_reg']} km"
                if vuoto_info["d_mag_reg"] is not None
                else "N/D"
            ),
            vuoto_info["mag_vic_reg"],
        )
        n_scop = len(vuoto_info["df_scoperti"])
        v4.metric(
            f"Competitor scoperti (>= {soglia_ws} km)",
            n_scop,
            f"su {vuoto_info['n_comp_reg']} competitor in regione",
        )

        if vuoto_info["n_pv_reg"] == 0 and vuoto_info["n_mag_reg"] == 0:
            st.warning(
                f"In **{reg_attiva}** non risultano sedi dirette Mondo Convenienza "
                f"mappate: il PV più vicino è **{vuoto_info['pv_vic_reg']}** "
                f"({vuoto_info['d_pv_reg']} km) e il magazzino più vicino è "
                f"**{vuoto_info['mag_vic_reg']}** ({vuoto_info['d_mag_reg']} km)."
            )

        sub_sc, sub_pr = st.tabs([
            f"Competitor Scoperti in {reg_attiva} ({n_scop})",
            f"Copertura per Provincia in {reg_attiva} ({len(vuoto_info['df_prov'])})",
        ])
        with sub_sc:
            df_sc = vuoto_info["df_scoperti"]
            if df_sc.empty:
                st.info(
                    f"Nessun competitor in {reg_attiva} oltre {soglia_ws} km "
                    "dal PV MC più vicino."
                )
            else:
                st.dataframe(df_sc, width="stretch", hide_index=True)
        with sub_pr:
            df_pr = vuoto_info["df_prov"]
            if df_pr.empty:
                st.info(f"Nessuna provincia mappata in {reg_attiva}.")
            else:
                st.dataframe(df_pr, width="stretch", hide_index=True)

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
            st.info(
                f"Nessun competitor oltre {soglia_ws} km dai PV MC nell'area selezionata."
            )
        else:
            riep_ws = (
                df_ws.groupby(
                    ["Regione", "Provincia", "Fattibilità Logistica"],
                    as_index=False,
                )
                .agg(
                    Competitor_Presenti=("Insegna Competitor", "count"),
                    Principali_Insegne=(
                        "Insegna Competitor",
                        lambda s: ", ".join(sorted(set(s))[:4]),
                    ),
                    Dist_Media_PV_MC_km=(
                        "Dist. PV MC Più Vicino (km)",
                        "mean",
                    ),
                    Dist_Min_Magazzino_km=(
                        "Dist. Magazzino MC (km)",
                        "min",
                    ),
                    Magazzino_Rif=("Magazzino MC di Riferimento", "first"),
                )
                .sort_values(
                    ["Competitor_Presenti", "Dist_Min_Magazzino_km"],
                    ascending=[False, True],
                )
            )
            riep_ws["Dist_Media_PV_MC_km"] = riep_ws[
                "Dist_Media_PV_MC_km"
            ].round(1)
            st.dataframe(riep_ws, width="stretch", hide_index=True)
            with st.expander("Dettaglio puntuale competitor negli Spazi Bianchi"):
                st.dataframe(df_ws, width="stretch", hide_index=True)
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
                "PV Mondo Convenienza",
                "Regione",
                "Provincia",
                "Score Pressione",
                "Competitor <= 10 km",
                "Competitor <= 25 km",
                "Competitor Più Vicino",
                "Dist. Minima (km)",
                "Magazzino MC Più Vicino",
                "Dist. Magazzino (km)",
            ]
            st.dataframe(df_p_all[cols_exec], width="stretch", hide_index=True)

st.subheader(f"Dettaglio Competitor — {reg_attiva}")
if df_comp_area.empty:
    st.info("Nessun competitor nel perimetro selezionato.")
else:
    riep = (
        df_comp_area.groupby("insegna", as_index=False)
        .agg(
            Sedi=("citta", "count"),
            Province=(
                "provincia",
                lambda s: ", ".join(sorted(set(p for p in s if p))),
            ),
            Città=(
                "citta",
                lambda s: ", ".join(sorted(set(c for c in s if c))),
            ),
        )
        .sort_values(["Sedi", "insegna"], ascending=[False, True])
    )
    st.dataframe(riep, width="stretch", hide_index=True)
    with st.expander(f"Elenco sedi competitor ({len(df_comp_area)})", expanded=False):
        st.dataframe(
            df_comp_area[["insegna", "provincia", "citta", "indirizzo"]].sort_values(
                ["insegna", "provincia", "citta"]
            ),
            width="stretch",
            hide_index=True,
        )

if not df_p_all.empty:
    critici = df_p_all[df_p_all["Fascia Pressione"] == "Alta Pressione"]
    st.subheader("Focus PV Critici in Alta Pressione")
    if critici.empty:
        st.info("Nessun PV in Alta Pressione nel perimetro selezionato.")
    else:
        for _, cr in critici.iterrows():
            st.error(
                f"**{cr['PV Mondo Convenienza']}** ({cr['Provincia']}) — "
                f"Score **{cr['Score Pressione']} / 100** | "
                f"1°: **{cr['Competitor Più Vicino']}** a "
                f"**{cr['Dist. Minima (km)']} km** ({cr['Città Competitor']}) | "
                f"Magazzino rif.: **{cr['Magazzino MC Più Vicino']}** "
                f"({cr['Dist. Magazzino (km)']} km)"
            )
            with st.expander(
                f"Competitor entro 10, 25 e 50 km — {cr['Città PV']}"
            ):
                st.markdown(
                    f"- **Entro 10 km ({cr['Competitor <= 10 km']}):** "
                    f"{cr['Dettaglio <= 10 km']}\n"
                    f"- **Entro 25 km ({cr['Competitor <= 25 km']}):** "
                    f"{cr['Dettaglio <= 25 km']}\n"
                    f"- **Entro 50 km ({cr['Competitor <= 50 km']}):** "
                    f"{cr['Dettaglio <= 50 km']}"
                )

st.subheader(f"Mappa — {reg_attiva}")
if df_flt.empty:
    st.warning("Nessuna sede corrisponde ai filtri selezionati.")
else:
    voci = {}
    for _, r in df_flt.iterrows():
        s = stile_sede(r["insegna"], r["tipo"])
        gk = f"{s['gruppo']}|{s['etichetta']}|{s['hex']}"
        voci.setdefault(
            gk,
            {"etichetta": s["etichetta"], "hex": s["hex"], "gruppo": s["gruppo"], "n": 0},
        )["n"] += 1

    focus_brand = st.session_state.get("focus_brand")
    with st.expander(
        "Legenda (clicca su un marchio per zoomare sulla mappa)", expanded=True
    ):
        if focus_brand:
            c_f1, c_f2 = st.columns([3, 1])
            c_f1.info(
                f"Focus mappa attivo su: **{focus_brand}** "
                "(+ Nostra Rete per riferimento)"
            )
            if c_f2.button("Mostra tutti i marchi", width="stretch"):
                st.session_state.pop("focus_brand", None)
                st.session_state["scroll_to_map"] = True
                st.rerun()

        l1, l2 = st.columns(2)
        gruppi_leg = [
            (l1, "**Nostra Rete**", lambda g: g != "Competitor"),
            (l2, "**Competitor**", lambda g: g == "Competitor"),
        ]
        for col_box, titolo, cond in gruppi_leg:
            with col_box:
                st.markdown(titolo)
                for idx_v, v in enumerate(voci.values()):
                    if cond(v["gruppo"]):
                        attivo = focus_brand == v["etichetta"]
                        b1, b2 = st.columns([0.1, 0.9])
                        dot_html = (
                            f'<div style="width:14px;height:14px;'
                            f'border-radius:50%;background:{v["hex"]};'
                            f'margin-top:10px;"></div>'
                        )
                        b1.markdown(dot_html, unsafe_allow_html=True)
                        btn_leg = f"{'▶ ' if attivo else ''}{v['etichetta']} ({v['n']})"
                        if b2.button(
                            btn_leg,
                            key=f"leg_{idx_v}_{v['etichetta']}",
                            width="stretch",
                            type="primary" if attivo else "secondary",
                        ):
                            st.session_state["focus_brand"] = (
                                None if attivo else v["etichetta"]
                            )
                            st.session_state["scroll_to_map"] = True
                            st.rerun()

    st.markdown('<div id="mappa-focus"></div>', unsafe_allow_html=True)
    if st.session_state.pop("scroll_to_map", False):
        scroll_js = (
            "<script>const el=window.parent.document.getElementById('mappa-focus');"
            "if(el){el.scrollIntoView({behavior:'smooth',block:'start'});}</script>"
        )
        components.html(scroll_js, height=0)

    if focus_brand:
        mask_m = df_flt.apply(
            lambda r: (
                stile_sede(r["insegna"], r["tipo"])["etichetta"] == focus_brand
                or stile_sede(r["insegna"], r["tipo"])["gruppo"] != "Competitor"
            ),
            axis=1,
        )
        mask_f = df_flt.apply(
            lambda r: stile_sede(r["insegna"], r["tipo"])["etichetta"] == focus_brand,
            axis=1,
        )
        df_mappa = df_flt[mask_m]
        df_focus_solo = df_flt[mask_f]
    else:
        df_mappa, df_focus_solo = df_flt, df_flt

    mappa = folium.Map(
        location=[float(df_mappa["lat"].mean()), float(df_mappa["lon"].mean())],
        zoom_start=8 if reg_attiva != "Tutte le regioni" else 6,
        tiles="OpenStreetMap",
    )
    for _, r in df_mappa.iterrows():
        s = stile_sede(r["insegna"], r["tipo"])
        pop_html = (
            f"<b>{r['insegna']}</b> ({r['tipo']})<br>"
            f"{r['citta']} ({r['provincia']})<br>{r['indirizzo']}"
        )
        folium.Marker(
            [float(r["lat"]), float(r["lon"])],
            tooltip=f"{r['insegna']} | {r['citta']} ({r['provincia']})",
            popup=pop_html,
            icon=folium.Icon(color=s["colore"], icon=s["icona"], prefix="fa"),
        ).add_to(mappa)

    if mostra_linee and not df_p.empty and not focus_brand:
        for _, r in df_p.iterrows():
            vic = bool(r["Dist. Minima (km)"] <= raggio_max)
            pts = [
                [float(r["pv_lat"]), float(r["pv_lon"])],
                [float(r["comp_lat"]), float(r["comp_lon"])],
            ]
            folium.PolyLine(
                pts,
                color="#dc2626" if vic else "#475569",
                weight=3 if vic else 2,
                opacity=0.85 if vic else 0.45,
                dash_array=None if vic else "5, 5",
                tooltip=(
                    f"{r['PV Mondo Convenienza']} <-> {r['Competitor Più Vicino']}: "
                    f"{r['Dist. Minima (km)']} km"
                ),
            ).add_to(mappa)

    bounds_df = (
        df_focus_solo
        if (focus_brand and not df_focus_solo.empty)
        else df_mappa
    )
    if len(bounds_df) > 1 and (reg_attiva != "Tutte le regioni" or focus_brand):
        mappa.fit_bounds(
            [
                [float(bounds_df["lat"].min()), float(bounds_df["lon"].min())],
                [float(bounds_df["lat"].max()), float(bounds_df["lon"].max())],
            ],
            padding=(25, 25),
        )
    elif len(bounds_df) == 1:
        mappa.location = [
            float(bounds_df.iloc[0]["lat"]),
            float(bounds_df.iloc[0]["lon"]),
        ]
        mappa.zoom_start = 13

    st_folium(
        mappa,
        width=1200,
        height=550,
        key=f"map_{reg_attiva}_{focus_brand}_{len(df_mappa)}",
        returned_objects=[],
    )

st.subheader("Indice di Pressione Competitiva")
if df_p.empty:
    st.info("Nessun Punto Vendita corrisponde ai filtri selezionati.")
else:
    tab = df_p.drop(columns=["pv_lat", "pv_lon", "comp_lat", "comp_lon"])
    st.dataframe(tab, width="stretch", hide_index=True)
    st.download_button(
        "Scarica CSV Pressione Competitiva",
        data=tab.to_csv(index=False).encode("utf-8"),
        file_name="pressione_competitiva_mc.csv",
        mime="text/csv",
    )

with st.expander("Tabella dati filtrati"):
    st.dataframe(df_flt, width="stretch", hide_index=True)
