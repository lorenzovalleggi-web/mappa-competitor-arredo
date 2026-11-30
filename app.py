import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Mappa Competitor & OOH - Mondo Convenienza", layout="wide"
)

st.title("Mappatura Punti Vendita & Competitor Arredo")
st.caption(
    "Analisi territoriale per Regione, Provincia e raggio di copertura"
    " cartellonistica"
)


# Caricamento dati
@st.cache_data
def carica_dati():
  return pd.read_csv("punti_vendita.csv")


df = carica_dati()

# --- BARRA LATERALE FILTRI ---
st.sidebar.header("Filtri Territoriali")

regioni = ["Tutte"] + sorted(df["regione"].dropna().unique().tolist())
regione_sel = st.sidebar.selectbox("Regione", regioni)

if regione_sel != "Tutte":
  df_filtrato = df[df["regione"] == regione_sel]
else:
  df_filtrato = df.copy()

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
st.sidebar.header("Analisi Raggio Cartellonistica")
mostra_raggio = st.sidebar.checkbox(
    "Mostra raggio attorno ai negozi Mondo Convenienza", value=True
)
raggio_km = st.sidebar.slider(
    "Raggio di presidio (km)", min_value=2, max_value=30, value=10, step=1
)

# --- METRICHE RAPIDE ---
col1, col2, col3 = st.columns(3)
n_mc = len(df_filtrato[df_filtrato["insegna"] == "Mondo Convenienza"])
n_comp = len(df_filtrato[df_filtrato["insegna"] != "Mondo Convenienza"])

col1.metric("Negozi Mondo Convenienza", n_mc)
col2.metric("Punti Vendita Competitor", n_comp)
col3.metric("Insegne Monitorate", df_filtrato["insegna"].nunique())

# --- COSTRUZIONE MAPPA ---
if not df_filtrato.empty:
  centro_lat = df_filtrato["lat"].mean()
  centro_lon = df_filtrato["lon"].mean()
  zoom = 10 if provincia_sel != "Tutte" else (8 if regione_sel != "Tutte" else 6)
else:
  centro_lat, centro_lon, zoom = 42.5, 12.5, 6

m = folium.Map(location=[centro_lat, centro_lon], zoom_start=zoom)

# Colori per insegna
colori_insegna = {
    "Mondo Convenienza": "green",
    "IKEA": "blue",
    "Poltronesofà": "red",
    "Conforama": "orange",
    "JYSK": "cadetblue",
    "Maisons du Monde": "purple",
}

for _, row in df_filtrato.iterrows():
  colore = colori_insegna.get(row["insegna"], "gray")
  icona = "home" if row["insegna"] == "Mondo Convenienza" else "shopping-cart"

  popup_html = f"""
    <b>{row['insegna']}</b><br>
    <i>{row['tipo']}</i><br>
    {row['indirizzo']} ({row['citta']} - {row['provincia']})
    """

  folium.Marker(
      location=[row["lat"], row["lon"]],
      popup=folium.Popup(popup_html, max_width=280),
      tooltip=f"{row['insegna']} - {row['citta']}",
      icon=folium.Icon(color=colore, icon=icona, prefix="fa"),
  ).add_to(m)

  # Cerchio di copertura attorno ai punti vendita Mondo Convenienza
  if mostra_raggio and row["insegna"] == "Mondo Convenienza":
    folium.Circle(
        location=[row["lat"], row["lon"]],
        radius=raggio_km * 1000,
        color="green",
        fill=True,
        fill_opacity=0.10,
        tooltip=f"Raggio {raggio_km} km da MC {row['citta']}",
    ).add_to(m)

st_folium(m, width=1200, height=580)

# --- TABELLA RIEPILOGATIVA ---
with st.expander("Visualizza elenco tabellare punti vendita filtrati"):
  st.dataframe(
      df_filtrato[
          ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]
      ],
      use_container_width=True,
  )
