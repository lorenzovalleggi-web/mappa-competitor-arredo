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
    migliore = min(
        ((haversine_km(lat, lon, float(r["lat"]), float(r["lon"])), r) for _, r in df_target.iterrows()),
        key=lambda x: x[0],
    )
    return migliore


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
        score = min(
            100.0,
            round(
                n10 * 35
                + max(0, n25 - n10) * 18
                + max(0, n50 - n25) * 8
                + max(0.0, (50 - min(dmin, 50)) / 50) * 25,
                1,
            ),
        )
        fascia = "Alta Pressione" if score >= 60 else ("Media Pressione" if score >= 30 else "Bassa Pressione")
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
            "Magazzino MC Più Vicino": f"{cmag['citta']} ({cmag['provincia']})" if cmag is not None else "N/D",
            "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
            "pv_lat": plat,
            "pv_lon": plon,
            "comp_lat": float(cmin["lat"]),
            "comp_lon": float(cmin["lon"]),
        })
    return pd.DataFrame(rows).sort_values(["Score Pressione", "Dist. Minima (km)"], ascending=[False, True]).reset_index(drop=True)


def calcola_spazi_bianchi(df_comp: pd.DataFrame, df_pv_all: pd.DataFrame, df_mag_all: pd.DataFrame, soglia_km: int) -> pd.DataFrame:
    if df_comp.empty or df_pv_all.empty:
        return pd.DataFrame()
    rows = []
    for _, c in df_comp.iterrows():
        clat, clon = float(c["lat"]), float(c["lon"])
        dpv, pv_vic = piu_vicino(clat, clon, df_pv_all)
        if dpv is not None and dpv >= soglia_km:
            dmag, mag_vic = piu_vicino(clat, clon, df_mag_all)
            fattibilita = (
                "Alta (Magazzino <= 50 km)" if (dmag is not None and dmag <= 50)
                else ("Media (Magazzino <= 100 km)" if (dmag is not None and dmag <= 100)
                else "Da valutare (Magazzino > 100 km)")
            )
            rows.append({
                "Regione": c["regione"],
                "Provincia": c["provincia"],
                "Città Competitor": c["citta"],
                "Insegna Competitor": c["insegna"],
                "Dist. PV MC Più Vicino (km)": round(dpv, 1),
                "PV MC di Riferimento": f"{pv_vic['citta']} ({pv_vic['provincia']})" if pv_vic is not None else "N/D",
                "Dist. Magazzino MC (km)": round(dmag, 1) if dmag is not None else None,
                "Magazzino MC di Riferimento": f"{mag_vic['citta']} ({mag_vic['provincia']})" if mag_vic is not None else "N/D",
                "Fattibilità Logistica": fattibilita,
            })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(["Dist. PV MC Più Vicino (km)", "Dist. Magazzino MC (km)"], ascending=[False, True]).reset_index(drop=True)


def analizza_vuoto_regione(
    regione: str,
    df_reg: pd.DataFrame,
    df_pv_all: pd.DataFrame,
    df_mag_all: pd.DataFrame,
    soglia_km: float,
    max_raggio_km: float = 120.0,
) -> dict:
    pv_reg = df_reg[df_reg["insegna"].str.lower().str.contains("mondo convenienza") & df_reg["tipo"].str.lower().str.contains("punto vendita")]
    mag_reg = df_reg[df_reg["insegna"].str.lower().str.contains("mondo convenienza") & df_reg["tipo"].str.lower().str.contains("magazzino")]
    comp_reg = df_reg[df_reg["tipo"].str.lower().str.contains("competitor")]

    lat_ref = float(df_reg["lat"].mean()) if not df_reg.empty else 41.9
    lon_ref = float(df_reg["lon"].mean()) if not df_reg.empty else 12.5

    d_pv_reg, pv_vic_reg = piu_vicino(lat_ref, lon_ref, df_pv_all)
    d_mag_reg, mag_vic_reg = piu_vicino(lat_ref, lon_ref, df_mag_all)

    scoperti = []
    for _, c in comp_reg.iterrows():
        clat, clon = float(c["lat"]), float(c["lon"])
        dpv, pv_v = piu_vicino(clat, clon, df_pv_all)
        dmag, mag_v = piu_vicino(clat, clon, df_mag_all)
        if dpv is not None and dpv >= soglia_km:
            scoperti.append({
                "Provincia": c["provincia"],
                "Città": c["citta"],
                "Insegna": c["insegna"],
                "Indirizzo": c["indirizzo"],
                "Dist. PV MC (km)": round(dpv, 1),
                "PV MC Rif.": f"{pv_v['citta']} ({pv_v['provincia']})" if pv_v is not None else "N/D",
                "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
                "Magazzino Rif.": f"{mag_v['citta']} ({mag_v['provincia']})" if mag_v is not None else "N/D",
            })

    df_scoperti = (
        pd.DataFrame(scoperti).sort_values(["Dist. PV MC (km)", "Dist. Magazzino (km)"], ascending=[False, True]).reset_index(drop=True)
        if scoperti else pd.DataFrame()
    )

    prov_rows = []
    for prov, grp in df_reg.groupby("provincia", dropna=False):
        if not prov:
            continue
        plat, plon = float(grp["lat"].mean()), float(grp["lon"].mean())
        dp, pv_p = piu_vicino(plat, plon, df_pv_all)
        dm, mag_p = piu_vicino(plat, plon, df_mag_all)
        n_c = int(grp["tipo"].str.lower().str.contains("competitor").sum())
        n_p = int((grp["insegna"].str.lower().str.contains("mondo convenienza") & grp["tipo"].str.lower().str.contains("punto vendita")).sum())
        cop_pv = max(0.0, min(100.0, (1.0 - min(dp, max_raggio_km) / max_raggio_km) * 100.0)) if dp is not None else 0.0
        cop_mag = max(0.0, min(100.0, (1.0 - min(dm, max_raggio_km) / max_raggio_km) * 100.0)) if dm is not None else 0.0
        score = round(cop_pv * 0.65 + cop_mag * 0.35, 1)
        prov_rows.append({
            "Provincia": prov,
            "Copertura (0-100)": score,
            "PV MC in Prov.": n_p,
            "Competitor": n_c,
            "Dist. PV MC (km)": round(dp, 1) if dp is not None else None,
            "PV MC Rif.": f"{pv_p['citta']} ({pv_p['provincia']})" if pv_p is not None else "N/D",
            "Dist. Magazzino (km)": round(dm, 1) if dm is not None else None,
           prov_rows.append({
            "Provincia": prov,
            "Copertura (0-100)": score,
            "PV MC in Prov.": n_p,
            "Competitor": n_c,
            "Dist. PV MC (km)": round(dp, 1) if dp is not None else None,
            "PV MC Rif.": f"{pv_p['citta']} ({pv_p['provincia']})" if pv_p is not None else "N/D",
            "Dist. Magazzino (km)": round(dm, 1) if dm is not None else None,
            "Magazzino Rif.": f"{mag_p['citta']} ({mag_p['provincia']})" if mag_p is not None else "N/D",
            "Fuori Soglia PV": bool(dp is not None and dp >= soglia_km),
        })'
