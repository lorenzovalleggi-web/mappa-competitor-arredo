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
    a = min(1.0, max(0.0, term_lat + term_lon))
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


def geocodifica_csv_in_app(csv_path: Path) -> tuple[int, int]:
    raw = pd.read_csv(
        csv_path,
        sep=",",
        header=None,
        names=COLONNE,
        usecols=COLONNE,
        engine="python",
        on_bad_lines="skip",
        encoding="utf-8",
        encoding_errors="replace",
    )
    has_header = (
        not raw.empty and str(raw.iloc[0]["insegna"]).strip().lower() == "insegna"
    )
    if has_header:
        raw = raw.iloc[1:].reset_index(drop=True)

    for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
        raw[col] = raw[col].fillna("").astype(str).str.strip()

    lat_num = pd.to_numeric(
        raw["lat"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    )
    lon_num = pd.to_numeric(
        raw["lon"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    )

    headers = {"User-Agent": "MappaCompetitorArredo/1.3 (geocoding-streamlit)"}
    cache = {}
    trovate = 0
    fallite = 0

    for idx, row in raw.iterrows():
        if pd.notna(lat_num.iloc[idx]) and pd.notna(lon_num.iloc[idx]):
            continue

        chiave = (
            row["indirizzo"].lower(),
            row["citta"].lower(),
            row["provincia"].upper(),
        )
        if chiave not in cache:
            lat, lon = None, None
            queries = []
            if row["indirizzo"]:
                queries.append(
                    f"{row['indirizzo']}, {row['citta']}, {row['provincia']}, Italia"
                )
            if row["citta"]:
                queries.append(
                    f"{row['citta']}, {row['provincia']}, {row['regione']}, Italia"
                )

            for q in queries:
                try:
                    r = requests.get(
                        "https://nominatim.openstreetmap.org/search",
                        params={
                            "q": q,
                            "format": "json",
                            "limit": 1,
                            "countrycodes": "it",
                        },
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


@st.cache_data
def load_csv(p_str: str, h: str) -> tuple[pd.DataFrame, int, dict]:
    p = Path(p_str)
    if not p.exists():
        return (
            pd.DataFrame(columns=COLONNE),
            0,
            {"totale": 0, "validi": 0, "mancanti": 0},
        )

    try:
        raw = pd.read_csv(
            p,
            sep=",",
            header=None,
            names=COLONNE,
            usecols=COLONNE,
            on_bad_lines="skip",
            encoding="utf-8",
            encoding_errors="replace",
        )
    except Exception:
        raw = pd.read_csv(
            p,
            sep=",",
            header=None,
            names=COLONNE,
            usecols=COLONNE,
            engine="python",
            on_bad_lines="skip",
            encoding="utf-8",
            encoding_errors="replace",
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

    lat_str = (
        raw["lat"].astype(str).str.strip().str.replace(",", ".", regex=False)
    )
    lon_str = (
        raw["lon"].astype(str).str.strip().str.replace(",", ".", regex=False)
    )
    raw["lat"] = pd.to_numeric(lat_str, errors="coerce")
    raw["lon"] = pd.to_numeric(lon_str, errors="coerce")

    valid_mask = (
        raw["lat"].notna()
        & raw["lon"].notna()
        & raw["lat"].between(-90.0, 90.0)
        & raw["lon"].between(-180.0, 180.0)
        & ~((raw["lat"] == 0.0) & (raw["lon"] == 0.0))
    )

    er_all = raw[raw["regione"] == "Emilia-Romagna"]
    er_validi = int(valid_mask.loc[er_all.index].sum())
    er_mancanti = int(len(er_all) - er_validi)

    ok = raw[valid_mask].reset_index(drop=True)
    diag_er = {
        "totale": int(len(er_all)),
        "validi": er_validi,
        "mancanti": er_mancanti,
    }
    return ok, tot - len(ok), diag_er
