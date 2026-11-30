import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Mappa Competitor & OOH - Mondo Convenienza", layout="wide"
)

st.title("Mappatura Punti Vendita & Competitor Arredo")
st.caption(
    "Analisi territoriale per Regione, Provincia, distanza da Mondo"
    " Convenienza e raggio cartellonistica"
)


@st.cache_data(ttl=60)
def carica_dati():
  file_path = "punti_vendita.csv"
  cols_attese = [
      "insegna",
      "tipo",
      "regione",
      "provincia",
      "citta",
      "indirizzo",
      "lat",
      "lon",
  ]

  def _leggi(sep, header_opt="infer"):
    return pd.read_csv(
        file_path, sep=sep, header=header_opt, engine="python", on_bad_lines="skip"
    )

  try:
    df = _leggi(",")
  except Exception:
    try:
      df = _leggi(";")
    except Exception:
      return pd.DataFrame(columns=cols_attese)

  if df.empty:
    return pd.DataFrame(columns=cols_attese)

  df.columns = [
      str(col).replace("\ufeff", "").strip().lower() for col in df.columns
  ]

  if "lat" not in df.columns and "latitudine" in df.columns:
    df = df.rename(columns={"latitudine": "lat"})
  if "lon" not in df.columns and "longitudine" in df.columns:
    df = df.rename(columns={"longitudine": "lon"})

  if ("lat" not in df.columns or "lon" not in df.columns) and len(df.columns) == 8:
    try:
      df_no_hdr = _leggi(",", header_opt=None)
      if len(df_no_hdr.columns) != 8:
        df_no_hdr = _leggi(";", header_opt=None)
      if len(df_no_hdr.columns) == 8:
        df_no_hdr.columns = cols_attese
        df = df_no_hdr
    except Exception:
      pass

  if "lat" not in df.columns or "lon" not in df.columns:
    st.error(
        "Colonne 'lat' o 'lon' non trovate in punti_vendita.csv. Colonne"
        f" rilevate: {list(df.columns)}"
    )
    return pd.DataFrame(columns=cols_attese)

  for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
    if col in df.columns:
      df[col] = df[col].astype(str).str.strip()

  for coord in ["lat", "lon"]:
    df[coord] = (
        df[coord].astype(str).str.replace(",", ".", regex=False).str.strip()
    )
    df[coord] = pd.to_numeric(df[coord], errors="coerce")

  df = df.dropna(subset=["lat", "lon"]).reset_index(drop=True)
  return df


def haversine_km(lat1, lon1, lat2_array, lon2_array):
  r = 6371.0
  lat1_rad = np.radians(lat1)
  lon1_rad = np.radians(lon1)
  lat2_rad = np.radians(lat2_array)
  lon2_rad = np.radians(lon2_array)

  dlat = lat2_rad - lat1_rad
  dlon = lon2_rad - lon1_rad

  a = (
      np.sin(dlat / 2.0) ** 2
      + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0) ** 2
  )
  c = 2 * np.arcsin(np.sqrt(a))
  return r * c


def calcola_distanze_mc(df):
  df_out = df.copy()
  if df_out.empty or "insegna" not in df_out.columns:
    df_out["mc_piu_vicino"] = "N/D"
    df_out["distanza_mc_km"] = np.nan
    return df_out

  df_mc = df_out[df_out["insegna"].str.lower() == "mondo convenienza"]
  if df_mc.empty:
    df_out["mc_piu_vicino"] = "Nessun MC nel dataset"
    df_out["distanza_mc_km"] = np.nan
    return df_out

  mc_lats = df_mc["lat"].to_numpy()
  mc_lons = df_mc["lon"].to_numpy()
  mc_nomi = (df_mc["citta"] + " (" + df_mc["provincia"] + ")").to_numpy()

  sedi_vicine = []
  distanze_km = []

  for _, row in df_out.iterrows():
    if row["insegna"].lower() == "mondo convenienza":
      sedi_vicine.append("Sede MC")
      distanze_km.append(0.0)
    else:
      dists = haversine_km(row["lat"], row["lon"], mc_lats, mc_lons)
      idx_min = int(np.argmin(dists))
      sedi_vicine.append(mc_nomi[idx_min])
      distanze_km.append(round(float(dists[idx_min]), 1))

  df_out["mc_piu_vicino"] = sedi_vicine
  df_out["distanza_mc_km"] = distanze_km
  return df_out


df = calcola_distanze_mc(carica_dati())

if df.empty:
  st.warning(
      "Nessun punto vendita valido caricato. Controlla che"
      " 'punti_vendita.csv' abbia intestazione"
      " 'insegna,tipo,regione,provincia,citta,indirizzo,lat,lon' e righe"
      " valide."
  )
else:
  st.sidebar.header("Filtri Territoriali")
  regioni = ["Tutte"] + sorted(df["regione"].dropna().unique().tolist())
  regione_sel = st.sidebar.selectbox("Regione", regioni)

  df_filtrato = (
      df[df["regione"] == regione_sel] if regione_sel != "Tutte" else df.copy()
  )

  province = ["Tutte"] + sorted(
      df_filtrato["provincia"].dropna().unique().tolist()
  )
  provincia_sel = st.sidebar.selectbox("Provincia", province)

  if provincia_sel != "Tutte":
    df_filtrato = df_filtrato[df_filtrato["provincia"] == provincia_sel]

  insegne_disponibili = sorted(df_filtrato["insegna"].dropna().unique().tolist())
  insegne_sel = st.sidebar.multiselect(
      "Insegne da visualizzare",
      options=insegne_disponibili,
      default=insegne_disponibili,
  )
  df_filtrato = df_filtrato[df_filtrato["insegna"].isin(insegne_sel)]

  st.sidebar.markdown("---")
  st.sidebar.header("Distanza & Raggio Cartellonistica")

  usa_filtro_distanza = st.sidebar.checkbox(
      "Filtra competitor per distanza max da MC", value=False
  )
  dist_max_km = st.sidebar.slider(
      "Distanza massima da MC (km)",
      min_value=1,
      max_value=100,
      value=25,
      step=1,
  )

  if usa_filtro_distanza and not df_filtrato.empty:
    is_mc = df_filtrato["insegna"].str.lower() == "mondo convenienza"
    dentro_distanza = df_filtrato["distanza_mc_km"] <= dist_max_km
    df_filtrato = df_filtrato[is_mc | dentro_distanza]

  mostra_raggio = st.sidebar.checkbox(
      "Mostra raggio attorno ai negozi Mondo Convenienza", value=True
  )
  raggio_km = st.sidebar.slider(
      "Raggio di presidio (km)", min_value=2, max_value=30, value=10, step=1
  )

  col1, col2, col3, col4 = st.columns(4)
  df_comp_filtrato = df_filtrato[
      df_filtrato["insegna"].str.lower() != "mondo convenienza"
  ]

  n_mc = len(
      df_filtrato[df_filtrato["insegna"].str.lower() == "mondo convenienza"]
  )
  n_comp = len(df_comp_filtrato)
  dist_media = (
      round(float(df_comp_filtrato["distanza_mc_km"].mean()), 1)
      if not df_comp_filtrato.empty
      and df_comp_filtrato["distanza_mc_km"].notna().any()
      else None
  )

  col1.metric("Negozi Mondo Convenienza", n_mc)
  col2.metric("Punti Vendita Competitor", n_comp)
  col3.metric("Insegne Monitorate", df_filtrato["insegna"].nunique())
  col4.metric(
      "Distanza Media Competitor da MC",
      f"{dist_media} km" if dist_media is not None else "N/D",
  )

  if not df_filtrato.empty:
    centro_lat = df_filtrato["lat"].mean()
    centro_lon = df
