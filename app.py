import hashlib
from pathlib import Path
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Sedi & Competitor", layout="wide")

CSV_PATH = Path("punti_vendita.csv")
COLONNE_ATTESE = ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo", "lat", "lon"]


def _hash_file(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.md5(path.read_bytes()).hexdigest()


@st.cache_data
def carica_dati(path_str: str, file_hash: str) -> pd.DataFrame:
    path = Path(path_str)
    if not path.exists():
        return pd.DataFrame(columns=COLONNE_ATTESE)

    df = pd.read_csv(
        path,
        header=None,
        names=COLONNE_ATTESE,
        usecols=range(8),
        on_bad_lines="skip",
    )

    if not df.empty and str(df.iloc[0]["insegna"]).strip().lower() == "insegna":
        df = df.iloc[1:].reset_index(drop=True)

    for col in ["insegna", "tipo", "regione", "provincia", "citta", "indirizzo"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df = df.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    return df


df = carica_dati(str(CSV_PATH), _hash_file(CSV_PATH))

st.title("Mappa Punti Vendita, Magazzini e Competitor")

if df.empty:
    st.error("Nessun dato valido trovato in punti_vendita.csv.")
    st.stop()

st.caption(f"Totale sedi caricate dal CSV: {len(df)} | Tipi: {df['tipo'].value_counts().to_dict()}")

# Filtri nella sidebar
st.sidebar.header("Filtri")

regioni = sorted(r for r in df["regione"].unique() if r)
regioni_sel = st.sidebar.multiselect("Regione", regioni, default=regioni)

df_step1 = df[df["regione"].isin(regioni_sel)] if regioni_sel else df.iloc[0:0]

province = sorted(p for p in df_step1["provincia"].unique() if p)
province_sel = st.sidebar.multiselect("Provincia", province, default=province)

df_step2 = df_step1[df_step1["provincia"].isin(province_sel)] if province_sel else df_step1.iloc[0:0]

tipi = sorted(t for t in df_step2["tipo"].unique() if t)
tipi_sel = st.sidebar.multiselect("Tipo sede", tipi, default=tipi)

df_filtrato = df_step2[df_step2["tipo"].isin(tipi_sel)] if tipi_sel else df_step2.iloc[0:0]

# Metriche rapide
c1, c2, c3, c4 = st.columns(4)
c1.metric("Sedi visibili", len(df_filtrato))
c2.metric("Punti Vendita", int(df_filtrato["tipo"].str.lower().str.contains("punto vendita").sum()))
c3.metric("Magazzini", int(df_filtrato["tipo"].str.lower().str.contains("magazzino").sum()))
c4.metric("Competitor", int(df_filtrato["tipo"].str.lower().str.contains("competitor").sum()))

if df_filtrato.empty:
    st.warning("Nessuna sede corrisponde ai filtri selezionati.")
else:
    centro_lat = float(df_filtrato["lat"].mean())
    centro_lon = float(df_filtrato["lon"].mean())
    mappa = folium.Map(location=[centro_lat, centro_lon], zoom_start=6)

    for _, row in df_filtrato.iterrows():
        tipo_low = row["tipo"].lower()
        insegna_low = row["insegna"].lower()

        if "magazzino" in tipo_low:
            colore = "darkblue"
            icona = "industry"
        elif "competitor" in tipo_low:
            colore = "green"
            icona = "shopping-cart"
        elif "mondo convenienza" in insegna_low:
            colore = "red"
            icona = "home"
        else:
            colore = "orange"
            icona = "map-marker"

        popup_html = (
            f"<b>{row['insegna']}</b> ({row['tipo']})<br>"
            f"{row['citta']} ({row['provincia']}) - {row['regione']}<br>"
            f"{row['indirizzo']}"
        )

        folium.Marker(
            location=[float(row["lat"]), float(row["lon"])],
            tooltip=f"{row['insegna']} | {row['citta']} ({row['provincia']})",
            popup=folium.Popup(popup_html, max_width=260),
            icon=folium.Icon(color=colore, icon=icona, prefix="fa"),
        ).add_to(mappa)

    st_folium(mappa, width="stretch", height=550, returned_objects=[])

with st.expander("Tabella dati filtrati"):
    st.dataframe(df_filtrato, width="stretch", hide_index=True)
