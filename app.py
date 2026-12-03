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
        dists = sorted(((haversine_km(plat, plon, float(c["lat"]), float(c["lon"])), c) for _, c in df_comp.iterrows()), key=lambda x: x[0])
        dmin, cmin = dists[0]
        dmag, cmag = piu_vicino(plat, plon, df_mag)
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
            "Città Competitor": cmin["citta"],
            "Magazzino MC Più Vicino": f"{cmag['citta']} ({cmag['provincia']})" if cmag is not None else "N/D",
            "Dist. Magazzino (km)": round(dmag, 1) if dmag is not None else None,
            "pv_lat": plat, "pv_lon": plon,
            "comp_lat": float(cmin["lat"]), "comp_lon": float(cmin["lon"]),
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
            "Magazzino Rif.": f"{mag_p['citta']} ({mag_p['provincia']})" if mag_p is not None else "N/D",
            "Fuori Soglia PV": bool(dp is not None and dp >= soglia_km),
        })

    df_prov = (
        pd.DataFrame(prov_rows).sort_values(["Copertura (0-100)", "Competitor", "Dist. Magazzino (km)"], ascending=[True, False, True]).reset_index(drop=True)
        if prov_rows else pd.DataFrame()
    )

    return {
        "regione": regione,
        "n_pv_reg": len(pv_reg),
        "n_mag_reg": len(mag_reg),
        "n_comp_reg": len(comp_reg),
        "d_pv_reg": round(d_pv_reg, 1) if d_pv_reg is not None else None,
        "pv_vic_reg": f"{pv_vic_reg['citta']} ({pv_vic_reg['provincia']})" if pv_vic_reg is not None else "N/D",
        "d_mag_reg": round(d_mag_reg, 1) if d_mag_reg is not None else None,
        "mag_vic_reg": f"{mag_vic_reg['citta']} ({mag_vic_reg['provincia']})" if mag_vic_reg is not None else "N/D",
        "df_scoperti": df_scoperti,
        "df_prov": df_prov,
    }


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

regioni_disp = sorted(r for r in df["regione"].unique() if r)
if st.session_state.get("reg_box") not in ["Tutte le regioni"] + regioni_disp:
    st.session_state["reg_box"] = "Tutte le regioni"

st.sidebar.header("Navigazione")
reg_attiva = st.sidebar.selectbox("Regione", ["Tutte le regioni"] + regioni_disp, key="reg_box")
if st.sidebar.button("Reset tutti i filtri", use_container_width=True):
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand", "scroll_to_map"]:
        st.session_state.pop(k, None)
    st.session_state["reg_box"] = "Tutte le regioni"
    st.rerun()

if st.session_state.get("prev_reg") != reg_attiva:
    st.session_state["prev_reg"] = reg_attiva
    for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
        st.session_state.pop(k, None)

# --- PULSANTI PER SINGOLA REGIONE ---
with st.expander("Selettore rapido per singola regione (clicca per analizzare il vuoto locale)", expanded=True):
    col_all, col_info = st.columns([1.4, 3.6])
    if col_all.button(
        f"{'▶ ' if reg_attiva == 'Tutte le regioni' else ''}Tutte le regioni",
        key="btn_reg_all",
        use_container_width=True,
        type="primary" if reg_attiva == "Tutte le regioni" else "secondary",
    ):
        st.session_state["reg_box"] = "Tutte le regioni"
        st.session_state["prev_reg"] = "Tutte le regioni"
        for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
            st.session_state.pop(k, None)
        st.rerun()
    col_info.caption("Seleziona una regione per focalizzare mappa, KPI e scheda del vuoto di copertura locale.")

    n_cols_reg = 4
    for start_idx in range(0, len(regioni_disp), n_cols_reg):
        row_regs = regioni_disp[start_idx : start_idx + n_cols_reg]
        cols_r = st.columns(n_cols_reg)
        for idx_c, r_nome in enumerate(row_regs):
            attiva = reg_attiva == r_nome
            n_comp_r = int((df[(df["regione"] == r_nome) & df["tipo"].str.lower().str.contains("competitor")]).shape[0])
            n_pv_r = int((df[(df["regione"] == r_nome) & df["insegna"].str.lower().str.contains("mondo convenienza") & df["tipo"].str.lower().str.contains("punto vendita")]).shape[0])
            badge_r = f"PV:{n_pv_r} · C:{n_comp_r}"
            if cols_r[idx_c].button(
                f"{'▶ ' if attiva else ''}{r_nome} ({badge_r})",
                key=f"btn_reg_{r_nome}",
                use_container_width=True,
                type="primary" if attiva else "secondary",
            ):
                st.session_state["reg_box"] = r_nome
                st.session_state["prev_reg"] = r_nome
                for k in ["prov_k", "tipo_k", "ins_k", "focus_brand"]:
                    st.session_state.pop(k, None)
                st.rerun()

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

with st.sidebar.expander("Opzioni Pressione, Spazi Bianchi & Linee", expanded=False):
    fasce_sel = st.multiselect("Fascia Pressione PV", ["Alta Pressione", "Media Pressione", "Bassa Pressione"], default=["Alta Pressione", "Media Pressione", "Bassa Pressione"])
    soglia_ws = st.slider("Soglia Spazio Bianco (distanza min da PV MC in km)", 15, 100, 30, 5)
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
df_pv_all_mc = df[df["insegna"].str.lower().str.contains("mondo convenienza") & df["tipo"].str.lower().str.contains("punto vendita")]
df_mag_all_mc = df[df["insegna"].str.lower().str.contains("mondo convenienza") & df["tipo"].str.lower().str.contains("magazzino")]
df_pv = df_flt[df_flt["insegna"].str.lower().str.contains("mondo convenienza") & df_flt["tipo"].str.lower().str.contains("punto vendita")]

df_p_all = calcola_pressione(df_pv, df[df["tipo"].str.lower().str.contains("competitor")] if confronto_naz else df_comp_area, df_mag_all_mc)
df_p = df_p_all[df_p_all["Fascia Pressione"].isin(fasce_sel)].reset_index(drop=True) if not df_p_all.empty else df_p_all
df_ws = calcola_spazi_bianchi(df_comp_area, df_pv_all_mc, df_mag_all_mc, soglia_ws)

# --- SCHEDA VUOTO DI COPERTURA PER SINGOLA REGIONE ---
if reg_attiva != "Tutte le regioni":
    vuoto_info = analizza_vuoto_regione(reg_attiva, df1, df_pv_all_mc, df_mag_all_mc, soglia_ws)
    with st.expander(f"Vuoto di Copertura & Competitor Scoperti — {reg_attiva}", expanded=True):
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Presidio MC in Regione", f"{vuoto_info['n_pv_reg']} PV / {vuoto_info['n_mag_reg']} Mag.")
        v2.metric(
            "PV MC più vicino",
            f"{vuoto_info['d_pv_reg']} km" if vuoto_info["d_pv_reg"] is not None else "N/D",
            vuoto_info["pv_vic_reg"],
        )
        v3.metric(
            "Magazzino MC più vicino",
            f"{vuoto_info['d_mag_reg']} km" if vuoto_info["d_mag_reg"] is not None else "N/D",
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
                f"In **{reg_attiva}** non risultano sedi dirette Mondo Convenienza mappate: "
                f"il PV di riferimento più vicino è **{vuoto_info['pv_vic_reg']}** ({vuoto_info['d_pv_reg']} km) "
                f"e il magazzino più vicino è **{vuoto_info['mag_vic_reg']}** ({vuoto_info['d_mag_reg']} km)."
            )

        sub_sc, sub_pr = st.tabs([
            f"Competitor Scoperti in {reg_attiva} ({n_scop})",
            f"Copertura per Provincia in {reg_attiva} ({len(vuoto_info['df_prov'])})",
        ])
        with sub_sc:
            if vuoto_info["df_scoperti"].empty:
                st.info(f"Nessun competitor in {reg_attiva} si trova oltre {soglia_ws} km dal punto vendita Mondo Convenienza più vicino.")
            else:
                st.dataframe(vuoto_info["df_scoperti"], use_container_width=True, hide_index=True)
        with sub_pr:
            if vuoto_info["df_prov"].empty:
                st.info(f"Nessuna provincia mappata in {reg_attiva}.")
            else:
                st.dataframe(vuoto_info["df_prov"], use_container_width=True, hide_index=True)

# --- NUOVO PANNELLO EXECUTIVE SUMMARY PER LA SEDE ---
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
            st.info(f"Nessun competitor oltre {soglia_ws} km dai punti vendita Mondo Convenienza nell'area selezionata.")
        else:
            riep_ws = (
                df_ws.groupby(["Regione", "Provincia", "Fattibilità Logistica"], as_index=False)
                .agg(
                    Competitor_Presenti=("Insegna Competitor", "count"),
                    Principali_Insegne=("Insegna Competitor", lambda s: ", ".join(sorted(set(s))[:4])),
                    Dist_Media_PV_MC_km=("Dist. PV MC Più Vicino (km)", "mean"),
                    Dist_Min_Magazzino_km=("Dist. Magazzino MC (km)", "min"),
                    Magazzino_Rif=("Magazzino MC di Riferimento", "first"),
                )
                .sort_values(["Competitor_Presenti", "Dist_Min_Magazzino_km"], ascending=[False, True])
            )
            riep_ws["Dist_Media_PV_MC_km"] = riep_ws["Dist_Media_PV_MC_km"].round(1)
            st.markdown("**Sintesi aree scoperte da nostri PV (ordinate per densità competitor e vicinanza a un nostro Magazzino):**")
            st.dataframe(riep_ws, use_container_width=True, hide_index=True)
            with st.expander("Dettaglio puntuale competitor negli Spazi Bianchi"):
                st.dataframe(df_ws, use_container_width=True, hide_index=True)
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
                "PV Mondo Convenienza", "Regione", "Provincia", "Score Pressione",
                "Competitor <= 10 km", "Competitor <= 25 km", "Competitor Più Vicino",
                "Dist. Minima (km)", "Magazzino MC Più Vicino", "Dist. Magazzino (km)",
            ]
