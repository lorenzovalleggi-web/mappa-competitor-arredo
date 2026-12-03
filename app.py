import hashlib
import math
import time
from pathlib import Path
import folium
import pandas as pd
import requests
import streamlit as st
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
    df_comp: pd.DataFrame
