import folium
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Mappa Competitor Arredo", layout="wide")
st.title("Mappatura Competitor & Cartellonistica")

# Mappa centrata sull'Italia
m = folium.Map(location=[42.5, 12.5], zoom_start=6)
st_folium(m, width=1100, height=550)
