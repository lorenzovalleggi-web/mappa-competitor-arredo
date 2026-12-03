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
    return min(
        ((haversine_km(lat, lon, float(r["lat"]), float(r["lon"])), r) for _, r in df_target.iterrows()),
        key=lambda x: x[0],
    )


def fmt_raggio(items: list) -> str:
    return "Nessuno" if not items else ", ".join(f"{c['insegna']} ({c['citta']} {d:.1f} km)" for d, c in items)


def calcola_pressione(df_pv: pd.DataFrame, df_comp: pd.DataFrame, df_mag: pd.DataFrame) -> pd.DataFrame:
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
        dmag, cmag = piu_vicino(plat, plon, df_mag)
        e10 = [x for x in dists if x[0] <= 10]
        e25 = [x for x in dists if x[0] <= 25]
        e50 = [x for x in dists if x[0] <= 50]
        n10, n25, n50 = len(e10), len(e25), len(e50)
        score = min(100.0, round(n10 * 35 + max(0, n25 - n10) * 18 + max(0, n50 - n25) * 8 + max(0.0, (50 - min(dmin, 50)) / 50) * 25, 1))
        fascia = "Alta Pressione" if score >= 60 else ("Media Pressione" if score >= 30 else "Bassa Pressione")
       def calcola_pressione(df_pv: pd.DataFrame, df_comp: pd.DataFrame, df_mag: pd.DataFrame) -> pd.DataFrame:
    if df_pv.empty or df_comp.empty:
        return pd.DataFrame()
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
        dmag, cmag = piu_vicino(plat, plon, df_mag)
        e10 = [x for x in dists if x[0] <= 10]
        e25 = [x for x in dists if x[0] <= 25]
        e50 = [x for x in dists if x[0] <= 50]
        n10, n25, n50 = len(e10), len(e25), len(e50)
        score = min(
            100.0,
            round(
                n10 * 35 + max(0, n25 - n10) * 18 + max(0, n50 - n25) * 8 + max(0.0, (50 - min(dmin, 50)) / 50) * 25,
                1,
            ),
        )
        fascia = "Alta Pressione" if score >= 60 else ("Media Pressione" if score >= 30 else "Bassa Pressione")
        rec = {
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
            "Magazzino MC Più Vicino": f"{cmag['citta']} ({cmag['provincia']})" if cmag is not None else "N/D",
            "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
            "pv_lat": plat,
            "pv_lon": plon,
            "comp_lat": float(cmin["lat"]),
            "comp_lon": float(cmin["lon"]),
        }
        rows.append(rec)
    return pd.DataFrame(rows).sort_values(["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]).reset_index(drop=True)
            "PV Mondo Convenienza": f"{pv['insegna']} - {pv['citta']}",
            "Regione": pv["regione"],
            "Provincia": pv["provincia"],
            "Città PV": pv["citta"],
            "Score Pressione": score
