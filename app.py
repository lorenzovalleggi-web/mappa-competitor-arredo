import folium

def crea_marker_mc(row):
    is_magazzino = row["tipo"].strip().lower() == "magazzino"
    
    # PV: rosso pieno con testo bianco | Magazzino: blu scuro con bordo chiaro
    bg_color = "#1e3a8a" if is_magazzino else "#e11d48"
    border = "2px dashed #ffffff" if is_magazzino else "2px solid #ffffff"
    size = 28 if is_magazzino else 32
    label_tipo = "Magazzino" if is_magazzino else "Punto Vendita"

    icon_html = f"""
    <div style="
        width: {size}px;
        height: {size}px;
        border-radius: 50%;
        background-color: {bg_color};
        border: {border};
        color: #ffffff;
        font-family: Arial, sans-serif;
        font-weight: 800;
        font-size: 11px;
        letter-spacing: 0.5px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 5px rgba(0,0,0,0.4);
    ">
        MC
    </div>
    """

    popup_html = (
        f"<b>Mondo Convenienza - {label_tipo}</b><br>"
        f"{row['citta']} ({row['provincia']})<br>"
        f"{row['indirizzo']}"
    )

    return folium.Marker(
        location=[row["lat"], row["lon"]],
        tooltip=f"MC ({label_tipo}) - {row['citta']} ({row['provincia']})",
        popup=folium.Popup(popup_html, max_width=250),
        icon=folium.DivIcon(
            html=icon_html,
            icon_size=(size, size),
            icon_anchor=(size // 2, size // 2),
        ),
    )
