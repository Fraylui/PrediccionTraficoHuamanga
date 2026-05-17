"""
Motor de modelo — predicción con Random Forest, simulación de cierres y factor climático.

¿Qué hace este módulo?
  Carga el modelo entrenado desde disco y expone funciones para que la app Streamlit
  pueda hacer predicciones de tráfico sin conocer los detalles internos del modelo.

Funciones principales:
  cargar_modelo()       → Carga el modelo, encoder y scaler desde models/ (con caché)
  predecir()            → Predice vehículos por tipo para una vía/hora/día dados
  predecir_total()      → Suma de todos los tipos (o solo uno si se filtra)
  simular_cierre()      → Simula cerrar una vía y redistribuye su tráfico a alternas
  nivel_trafico()       → Clasifica el tráfico como BAJO / MEDIO / ALTO / CRÍTICO

Factor climático:
  Si llueve, el flujo vehicular se reduce un 35% (FACTOR_LLUVIA = 0.65).
  Esto simula que la lluvia reduce la velocidad y el número de viajes.
"""
import os, json
import numpy as np
import joblib
import streamlit as st

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

TIPOS_VEHICULO = ["auto", "mototaxi", "moto", "combi", "bus", "camion", "bicicleta"]

# Factor de penalización por lluvia (velocidad y flujo se reducen)
FACTOR_LLUVIA = 0.65

@st.cache_resource(show_spinner=False)
def cargar_modelo():
    """
    Carga el modelo, encoder, scaler y metadatos desde la carpeta models/.
    Usa @st.cache_resource para cargar solo una vez por sesión (el modelo pesa ~544 MB).
    """
    model  = joblib.load(os.path.join(MODELS_DIR, "modelo_trafico.pkl"))
    enc    = joblib.load(os.path.join(MODELS_DIR, "encoder.pkl"))
    scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))
    with open(os.path.join(MODELS_DIR, "modelo_meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    return model, enc, scaler, meta

@st.cache_data(show_spinner=False)
def predecir_cached(nombre_via: str, tipo_via: str, longitud: float,
                    hora: int, dia_semana: int, es_festivo: bool,
                    clima_lluvia: bool = False) -> dict[str, float]:
    """Versión cacheada de predecir — evita recalcular las mismas entradas."""
    model, enc, scaler, _ = cargar_modelo()
    return predecir(model, enc, scaler, nombre_via, tipo_via, longitud,
                    hora, dia_semana, es_festivo, clima_lluvia)

def predecir(model, enc, scaler,
             nombre_via: str, tipo_via: str, longitud: float,
             hora: int, dia_semana: int, es_festivo: bool,
             clima_lluvia: bool = False) -> dict[str, float]:
    """Predice cantidad de vehículos por tipo para una vía/hora/día dados."""
    tv_classes = list(enc["veh"].classes_)
    resultados = {}
    for tv in TIPOS_VEHICULO:
        tv_key = tv if tv in tv_classes else tv_classes[0]
        tv_enc = enc["veh"].transform([tv_key])[0]
        try:
            via_enc = enc["via"].transform([tipo_via])[0]
        except Exception:
            via_enc = 0
        es_fin = 1 if dia_semana >= 5 else 0
        X = np.array([[hora, dia_semana, tv_enc, via_enc, longitud,
                       int(es_festivo), es_fin]])
        X_s = scaler.transform(X)
        val = float(model.predict(X_s)[0])
        val = max(0.0, val)
        if clima_lluvia:
            val *= FACTOR_LLUVIA
        resultados[tv] = round(val, 1)
    return resultados

def predecir_total(model, enc, scaler,
                   nombre_via: str, tipo_via: str, longitud: float,
                   hora: int, dia_semana: int, es_festivo: bool,
                   clima_lluvia: bool = False,
                   filtro_vehiculo: str | None = None) -> float:
    """Devuelve el total de vehículos (suma de todos los tipos o uno solo)."""
    res = predecir(model, enc, scaler, nombre_via, tipo_via, longitud,
                   hora, dia_semana, es_festivo, clima_lluvia)
    if filtro_vehiculo and filtro_vehiculo in res:
        return res[filtro_vehiculo]
    return sum(res.values())

def simular_cierre(model, enc, scaler,
                   via_cerrada: str, tipo_via: str, longitud: float,
                   hora: int, dia_semana: int, es_festivo: bool,
                   vias_alternas: list[dict],
                   clima_lluvia: bool = False) -> dict:
    """
    Simula el cierre de una vía y redistribuye su tráfico hacia las vías alternas.
    Retorna: tráfico original, tráfico redistribuido por vía alterna.
    """
    trafico_original = predecir(model, enc, scaler, via_cerrada, tipo_via, longitud,
                                hora, dia_semana, es_festivo, clima_lluvia)
    total_original = sum(trafico_original.values())

    if not vias_alternas:
        return {"original": total_original, "alternas": [], "total_desviado": 0}

    # Distribuir proporcionalmente por capacidad (tipo de vía * longitud)
    _CAPACIDAD = {
        "trunk": 4.5, "primary": 4.0, "secondary": 3.0, "tertiary": 2.2,
        "unclassified": 1.5, "residential": 1.0, "living_street": 0.8,
        "service": 0.6, "road": 1.2,
    }
    pesos = []
    for v in vias_alternas:
        cap = _CAPACIDAD.get(v["tipo_via"], 1.0) * max(0.3, v["longitud"] / 500)
        pesos.append(cap)
    total_peso = sum(pesos) or 1.0

    alternas_result = []
    for i, v in enumerate(vias_alternas):
        fraccion = pesos[i] / total_peso
        trafico_alterna_base = predecir(
            model, enc, scaler,
            v["nombre_via"], v["tipo_via"], v["longitud"],
            hora, dia_semana, es_festivo, clima_lluvia
        )
        trafico_desviado = {k: round(val + val * fraccion * 0.8, 1)
                            for k, val in trafico_alterna_base.items()}
        alternas_result.append({
            "nombre_via":      v["nombre_via"],
            "tipo_via":        v["tipo_via"],
            "dist_m":          v.get("dist_m", 0),
            "trafico_base":    sum(trafico_alterna_base.values()),
            "trafico_con_desvio": sum(trafico_desviado.values()),
            "incremento_pct": round(fraccion * 80, 1),
        })

    return {
        "original":       total_original,
        "alternas":       alternas_result,
        "total_desviado": total_original,
    }

def nivel_trafico(n: float) -> tuple[str, str, str]:
    """
    Clasifica un número de vehículos en un nivel de congestión.
    Devuelve: (etiqueta, color_hex, emoji_semaforo)
      < 10 vehículos  → BAJO    (verde)
      10-29           → MEDIO   (amarillo)
      30-59           → ALTO    (naranja)
      60+             → CRÍTICO (rojo)
    """
    if n < 10:  return ("BAJO",    "#00C48C", "🟢")
    if n < 30:  return ("MEDIO",   "#FFD32A", "🟡")
    if n < 60:  return ("ALTO",    "#F5A623", "🟠")
    return              ("CRÍTICO", "#FF4757", "🔴")
