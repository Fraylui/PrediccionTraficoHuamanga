"""
Motor de navegación — OSRM Map Matching, rutas y resolución de nombres de calles.

¿Qué hace este módulo?
  Conecta la app con dos servicios externos para calcular rutas reales en Huamanga:
    - OSRM (Open Source Routing Machine): calcula rutas por la red vial real
    - Nominatim (OpenStreetMap): busca lugares y resuelve nombres de calles por GPS

Funciones principales:
  nominatim_buscar()        → Busca un lugar en Huamanga por texto (autocompletado)
  nominatim_reverse()       → Obtiene el nombre de la calle más cercana a un punto GPS
  resolver_nombre_calle()   → Combina CSV local + Nominatim para el mejor nombre posible
  osrm_match()              → Ajusta coordenadas GPS a la red vial real (Map Matching)
  osrm_ruta()               → Calcula la ruta entre dos puntos con instrucciones en español

Jerarquía para resolver nombres de calles:
  1. CSV local (offline, más rápido)
  2. Nombre dado por OSRM
  3. Nominatim reverse geocoding (online)
  4. Fallback: "Calle sin nombre"
"""
import requests
import streamlit as st
from data_engine import lookup_via_por_coords, vias_con_nombre, haversine

_HEADERS = {"User-Agent": "TraficoHuamanga/4.0 (proyecto academico Ayacucho Peru)"}
_OSRM    = "http://router.project-osrm.org"
_NOM_URL = "https://nominatim.openstreetmap.org"
_BBOX    = "-74.27,-13.10,-74.18,-13.22"

# ── Nominatim (geocodificación) ───────────────────────────────────────────────
@st.cache_data(ttl=120, show_spinner=False)
def nominatim_buscar(texto: str) -> list[dict]:
    """
    Busca un lugar en Huamanga usando Nominatim (base de datos geográfica de OpenStreetMap).
    Limita los resultados al bounding box de Huamanga (viewbox + bounded=1).
    Caché de 120 segundos para no repetir búsquedas iguales.
    """
    if not texto or len(texto.strip()) < 3:
        return []
    try:
        r = requests.get(
            f"{_NOM_URL}/search",
            params={
                "q": f"{texto.strip()} Huamanga Ayacucho Peru",
                "format": "json", "addressdetails": 1,
                "limit": 5, "bounded": 1, "viewbox": _BBOX,
            },
            headers=_HEADERS, timeout=6,
        )
        if r.status_code != 200:
            return []
        resultados = []
        for item in r.json():
            addr = item.get("address", {})
            etiqueta = item.get("display_name", "").split(",")[0]
            detalle  = ", ".join(filter(None, [
                addr.get("road", ""), addr.get("suburb", ""),
                addr.get("city", addr.get("town", "")),
            ]))
            resultados.append({
                "nombre":  etiqueta,
                "detalle": detalle[:60],
                "lat":     float(item["lat"]),
                "lon":     float(item["lon"]),
            })
        return resultados
    except Exception:
        return []

@st.cache_data(ttl=300, show_spinner=False)
def nominatim_reverse(lat: float, lon: float) -> str | None:
    """Devuelve el nombre de calle más cercano a (lat,lon) según Nominatim."""
    try:
        r = requests.get(
            f"{_NOM_URL}/reverse",
            params={"lat": lat, "lon": lon, "format": "json", "zoom": 17},
            headers=_HEADERS, timeout=5,
        )
        if r.status_code != 200:
            return None
        data = r.json()
        addr = data.get("address", {})
        return addr.get("road") or addr.get("pedestrian") or addr.get("path")
    except Exception:
        return None

# ── Resolución de nombre de calle ─────────────────────────────────────────────
def resolver_nombre_calle(lat: float, lon: float,
                          nombre_osrm: str | None,
                          rv_df=None) -> str:
    """
    Devuelve el mejor nombre local para una coordenada.
    Jerarquía: CSV local → Nominatim reverse → nombre OSRM → 'Calle sin nombre'
    """
    # 1. Intentar con el CSV de 806 vías (más rápido, offline)
    match_local = lookup_via_por_coords(lat, lon, rv_df, max_dist_m=80)
    if match_local:
        return match_local["nombre_via"]

    # 2. Nombre de OSRM si es válido
    if nombre_osrm and nombre_osrm.strip() and nombre_osrm.lower() not in (
        "", "null", "none", "unnamed road", "sin nombre"
    ):
        return nombre_osrm.strip()

    # 3. Nominatim reverse geocoding
    nom = nominatim_reverse(lat, lon)
    if nom:
        return nom

    return "Calle sin nombre"

# ── Map Matching ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=600, show_spinner=False)
def osrm_match(coords: list[tuple[float, float]]) -> dict | None:
    """
    Ajusta coordenadas GPS a la red vial real usando OSRM /match.
    Corrige el "drift" del GPS: si el punto cae en un edificio, lo mueve a la calle más cercana.
    Esto hace que las rutas calculadas empiecen y terminen exactamente en una calle.
    """
    """
    Ajusta una lista de (lat,lon) a la red vial usando OSRM /match.
    coords: [(lat,lon), (lat,lon), ...]
    Retorna el tracepoint más cercano del inicio y fin, snapeados a la red.
    """
    if len(coords) < 2:
        return None
    coord_str = ";".join(f"{lon},{lat}" for lat, lon in coords)
    try:
        r = requests.get(
            f"{_OSRM}/match/v1/driving/{coord_str}",
            params={"overview": "false", "geometries": "geojson", "tidy": "true"},
            headers=_HEADERS, timeout=8,
        )
        if r.status_code != 200:
            return None
        data = r.json()
        if data.get("code") != "Ok" or not data.get("tracepoints"):
            return None
        # Devuelve los tracepoints con coordenadas snappeadas
        snapped = []
        for tp in data["tracepoints"]:
            if tp is None:
                continue
            loc = tp.get("location", [None, None])
            snapped.append({"lat": loc[1], "lon": loc[0]})
        return {"snapped": snapped} if len(snapped) >= 2 else None
    except Exception:
        return None

# ── Ruta OSRM ─────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def osrm_ruta(lon_o: float, lat_o: float,
              lon_d: float, lat_d: float) -> dict | None:
    """
    Calcula la ruta real entre dos puntos usando OSRM (motor de ruteo sobre OpenStreetMap).
    Pasos del proceso:
      1. Map Matching: ajusta origen y destino a la red vial
      2. Solicita ruta con pasos e instrucciones detalladas
      3. Resuelve el nombre de cada calle con el CSV local o Nominatim
      4. Calcula la velocidad promedio desde las anotaciones de OSRM
    Caché de 1 hora porque las calles de Huamanga no cambian frecuentemente.
    """
    """
    Obtiene ruta real usando OSRM con Map Matching previo.
    Usa steps=true y annotations=true. Resuelve nombres de calles localmente.
    """
    # Paso 1 — Map Matching para ajustar coords de inicio/fin a la red vial
    match = osrm_match([(lat_o, lon_o), (lat_d, lon_d)])
    if match and len(match["snapped"]) >= 2:
        lat_o_s = match["snapped"][0]["lat"]
        lon_o_s = match["snapped"][0]["lon"]
        lat_d_s = match["snapped"][-1]["lat"]
        lon_d_s = match["snapped"][-1]["lon"]
    else:
        lat_o_s, lon_o_s = lat_o, lon_o
        lat_d_s, lon_d_s = lat_d, lon_d

    # Paso 2 — Solicitar ruta con steps + annotations
    try:
        url = (f"{_OSRM}/route/v1/driving/"
               f"{lon_o_s},{lat_o_s};{lon_d_s},{lat_d_s}"
               f"?overview=full&geometries=geojson&steps=true&annotations=true")
        r = requests.get(url, headers=_HEADERS, timeout=10)
        if r.status_code != 200:
            return None
        ruta  = r.json()["routes"][0]
        coords = ruta["geometry"]["coordinates"]  # [[lon,lat],...]
        dist   = ruta["legs"][0]["distance"]
        dur    = ruta["legs"][0]["duration"]

        # Paso 3 — Post-procesar nombres de pasos con resolución local
        rv_df = vias_con_nombre()
        pasos = []
        for step in ruta["legs"][0].get("steps", []):
            instruccion  = step.get("maneuver", {}).get("type", "")
            modifier     = step.get("maneuver", {}).get("modifier", "")
            nombre_osrm  = step.get("name", "")
            distancia_p  = step.get("distance", 0)

            if distancia_p <= 10:
                continue

            # Coordenada del maneuver para resolver nombre local
            maneuver_loc = step.get("maneuver", {}).get("location", [None, None])
            if maneuver_loc[0] and maneuver_loc[1]:
                nombre_calle = resolver_nombre_calle(
                    maneuver_loc[1], maneuver_loc[0], nombre_osrm, rv_df
                )
            else:
                nombre_calle = nombre_osrm or "calle sin nombre"

            texto = _osrm_instruccion(instruccion, modifier, nombre_calle, distancia_p)
            if texto:
                pasos.append(texto)

        # Velocidad promedio estimada (anotaciones de duración por segmento)
        velocidad_kmh = None
        anns = ruta["legs"][0].get("annotation", {})
        durs = anns.get("duration", [])
        dists = anns.get("distance", [])
        if durs and dists:
            total_dur  = sum(durs)
            total_dist = sum(dists)
            if total_dur > 0:
                velocidad_kmh = round((total_dist / total_dur) * 3.6, 1)

        return {
            "coords": coords,
            "dist":   dist,
            "dur":    dur,
            "pasos":  pasos,
            "velocidad_kmh": velocidad_kmh,
            "map_matched": match is not None,
        }
    except Exception:
        return None

# ── Instrucciones de navegación en español ────────────────────────────────────
# OSRM devuelve instrucciones en inglés ("turn", "left", "right").
# Este diccionario y función las traducen al español para mostrar en la app.
_MODIF_ES = {
    "left":        "a la izquierda",
    "right":       "a la derecha",
    "slight left": "ligeramente a la izquierda",
    "slight right":"ligeramente a la derecha",
    "sharp left":  "fuerte a la izquierda",
    "sharp right": "fuerte a la derecha",
    "straight":    "recto",
    "uturn":       "giro en U",
}

def _osrm_instruccion(tipo: str, modifier: str, calle: str, dist_m: float) -> str:
    mod_es = _MODIF_ES.get((modifier or "").lower(), modifier or "")
    prefijos = {
        "depart":      "Comienza en",
        "arrive":      "Llegaste a tu destino",
        "turn":        f"Gira {mod_es}" if mod_es else "Gira en",
        "continue":    "Continúa por",
        "roundabout":  "Toma la rotonda hacia",
        "merge":       "Incorpora al",
        "fork":        "En el cruce toma",
        "new name":    "Continúa por",
        "end of road": f"Al final gira {mod_es}" if mod_es else "Al final de la calle",
    }
    texto_tipo = prefijos.get(tipo, "Continúa por")
    calle_txt  = f" {calle}" if calle and calle != "Calle sin nombre" else ""
    dist_txt   = f" ({dist_m:.0f} m)" if dist_m > 20 else ""
    if tipo == "arrive":
        return "🏁 Llegaste a tu destino"
    return f"{texto_tipo}{calle_txt}{dist_txt}"
