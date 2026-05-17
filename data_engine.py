"""
Motor de datos — carga, caché y utilidades geoespaciales.

¿Qué hace este módulo?
  Centraliza toda la lógica de acceso a los datos del proyecto.
  La app Streamlit (app.py) importa este módulo para obtener los DataFrames
  sin preocuparse de rutas, encodings ni transformaciones.

Funciones principales:
  cargar_trafico()         → DataFrame con los 700k+ registros de tráfico vehicular
  cargar_red_vial()        → DataFrame con las 7,143 vías de Huamanga (OSM)
  vias_con_nombre()        → Subconjunto filtrado: una fila por vía vehicular con nombre
  haversine()              → Distancia en metros entre dos coordenadas GPS
  lookup_via_por_coords()  → Encuentra la vía más cercana a un punto GPS
  vias_vecinas()           → Lista las N vías más cercanas a una vía dada

Caché: todas las funciones de carga usan @st.cache_data para que Streamlit
  no relean los CSV en cada interacción del usuario (mejora la velocidad).
"""
import os, json, math, re
import pandas as pd
import numpy as np
import streamlit as st

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_DIR    = os.path.join(BASE_DIR, "data")
TRAFICO_CSV = os.path.join(DATA_DIR, "trafico_vehicular_huamanga.csv")
RED_CSV     = os.path.join(DATA_DIR, "red_vial_huamanga_estructurado.csv")

# ── Corrección de codificación de texto ───────────────────────────────────────
# Algunos nombres de vías pueden llegar malcodificados (latin-1 interpretado como UTF-8).
# Esta función intenta reparar esos textos antes de mostrarlos en la app.
def _fix_enc(s):
    if not isinstance(s, str):
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s

# ── Carga principal de datos ──────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def cargar_trafico() -> pd.DataFrame:
    """Carga el dataset de tráfico desde CSV. El resultado queda en caché para toda la sesión."""
    df = pd.read_csv(TRAFICO_CSV, encoding="utf-8-sig")
    df["hora"]     = pd.to_numeric(df["hora"], errors="coerce").fillna(0).astype(int)
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(0)
    df["fecha"]    = pd.to_datetime(df["fecha"], errors="coerce")
    for col in ["nombre_via", "evento"]:
        if col in df.columns:
            df[col] = df[col].map(_fix_enc)
    return df

@st.cache_data(show_spinner=False)
def cargar_red_vial() -> pd.DataFrame:
    """Carga la red vial de Huamanga (7,143 vías OSM) con coordenadas y tipo de cada vía."""
    rv = pd.read_csv(RED_CSV, encoding="utf-8-sig")
    for col in ["latitud", "longitud_geo", "longitud"]:
        if col in rv.columns:
            rv[col] = pd.to_numeric(rv[col], errors="coerce")
    for col in ["nombre_via", "tipo_via"]:
        if col in rv.columns:
            rv[col] = rv[col].map(_fix_enc)
    rv["nombre_via"] = rv["nombre_via"].fillna("Sin nombre")
    rv["tipo_via"]   = rv["tipo_via"].fillna("residential")
    return rv

@st.cache_data(show_spinner=False)
def vias_con_nombre() -> pd.DataFrame:
    """Devuelve una fila por vía única (la de mayor longitud), filtrada y válida."""
    rv = cargar_red_vial()
    _INVALIDOS = {
        "", "Sin nombre", "sin nombre", "sah",
        "Caseta serenazgo", "Avenida Circulación",
    }
    _NO_VEH = {"steps", "footway", "path", "pedestrian", "cycleway", "track", "bridleway"}
    _VEH    = {
        "motorway","motorway_link","trunk","trunk_link","primary","primary_link",
        "secondary","secondary_link","tertiary","tertiary_link","unclassified",
        "residential","living_street","road","service",
    }
    _RE_CODIGO = re.compile(r'^[A-Z]{2}-\d+', re.IGNORECASE)

    mask = (
        rv["nombre_via"].notna() &
        (~rv["nombre_via"].isin(_INVALIDOS)) &
        (~rv["tipo_via"].isin(_NO_VEH)) &
        (rv["tipo_via"].isin(_VEH)) &
        (~rv["nombre_via"].apply(lambda n: bool(_RE_CODIGO.match(str(n)))))
    )
    filtrado = rv[mask].copy()
    # Una fila por nombre único (mayor longitud)
    idx = filtrado.groupby("nombre_via")["longitud"].idxmax()
    return filtrado.loc[idx].reset_index(drop=True)

# ── Utilidades geoespaciales ──────────────────────────────────────────────────
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calcula la distancia en metros entre dos puntos GPS usando la fórmula de Haversine.
    Tiene en cuenta la curvatura de la Tierra. Precisión suficiente para distancias urbanas.
    """
    R = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl   = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dl/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def lookup_via_por_coords(lat: float, lon: float,
                          rv_df: pd.DataFrame | None = None,
                          max_dist_m: float = 300) -> dict | None:
    """Busca la vía del CSV más cercana a (lat, lon). Devuelve dict con nombre, tipo, longitud."""
    if rv_df is None:
        rv_df = vias_con_nombre()
    sub = rv_df[rv_df["latitud"].notna() & rv_df["longitud_geo"].notna()].copy()
    if sub.empty:
        return None
    sub["_dist"] = sub.apply(
        lambda r: haversine(lat, lon, r["latitud"], r["longitud_geo"]), axis=1
    )
    row = sub.loc[sub["_dist"].idxmin()]
    if row["_dist"] > max_dist_m:
        return None
    return {
        "nombre_via": row["nombre_via"],
        "tipo_via":   row["tipo_via"],
        "longitud":   float(row["longitud"]),
        "dist_m":     float(row["_dist"]),
    }

def vias_vecinas(nombre_via: str, n: int = 5,
                 rv_df: pd.DataFrame | None = None) -> list[dict]:
    """Devuelve las N vías más cercanas geográficamente a una vía dada."""
    if rv_df is None:
        rv_df = vias_con_nombre()
    origen = rv_df[rv_df["nombre_via"] == nombre_via]
    if origen.empty:
        return []
    lat0 = origen.iloc[0]["latitud"]
    lon0 = origen.iloc[0]["longitud_geo"]
    resto = rv_df[rv_df["nombre_via"] != nombre_via].copy()
    resto["_dist"] = resto.apply(
        lambda r: haversine(lat0, lon0, r["latitud"], r["longitud_geo"]), axis=1
    )
    top = resto.nsmallest(n, "_dist")
    return [
        {
            "nombre_via": r["nombre_via"],
            "tipo_via":   r["tipo_via"],
            "longitud":   float(r["longitud"]),
            "dist_m":     float(r["_dist"]),
        }
        for _, r in top.iterrows()
    ]
