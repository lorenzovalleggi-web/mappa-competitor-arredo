@st.cache_data
def carica_dati():
  file_path = "punti_vendita.csv"

  try:
    df = pd.read_csv(
        file_path, sep=",", engine="python", on_bad_lines="skip"
    )
  except Exception:
    df = pd.read_csv(
        file_path, sep=";", engine="python", on_bad_lines="skip"
    )

  if df.empty:
    return pd.DataFrame(
        columns=[
            "insegna",
            "tipo",
            "regione",
            "provincia",
            "citta",
            "indirizzo",
            "lat",
            "lon",
        ]
    )

  df.columns = [
      str(col).replace("\ufeff", "").strip().lower() for col in df.columns
  ]

  # Eventuali alias comuni per latitudine e longitudine
  if "lat" not in df.columns and "latitudine" in df.columns:
    df = df.rename(columns={"latitudine": "lat"})
  if "lon" not in df.columns and "longitudine" in df.columns:
    df = df.rename(columns={"longitudine": "lon"})

  if "lat" not in df.columns or "lon" not in df.columns:
    st.error(
        "Colonne 'lat' o 'lon' non trovate in punti_vendita.csv. Colonne"
        f" rilevate: {list(df.columns)}"
    )
    return pd.DataFrame(
        columns=[
            "insegna",
            "tipo",
            "regione",
            "provincia",
            "citta",
            "indirizzo",
            "lat",
            "lon",
        ]
    )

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
