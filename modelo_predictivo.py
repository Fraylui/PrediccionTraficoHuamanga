"""
FASE 3 — Entrenamiento del modelo predictivo con Random Forest Regressor.

¿Qué hace este script?
  Toma el dataset de tráfico generado en la Fase 1, lo prepara para Machine Learning
  y entrena un modelo Random Forest que aprende a predecir cuántos vehículos
  habrá en cualquier vía de Huamanga dado: hora, día, tipo de vehículo y festividad.

Algoritmo: Random Forest Regressor (sklearn)
  - Construye 200 árboles de decisión independientes.
  - Cada árbol aprende de una muestra aleatoria del dataset.
  - La predicción final es el promedio de los 200 árboles.
  - Ventaja: muy preciso, resistente al sobreajuste y sin preparación especial de datos.

Resultados guardados en models/:
  modelo_trafico.pkl  — el modelo entrenado (~544 MB)
  encoder.pkl         — codificador LabelEncoder para tipo_vehiculo y tipo_via
  scaler.pkl          — normalizador StandardScaler para escalar las variables
  modelo_meta.json    — métricas y listas de clases para la app Streamlit
"""
import sys, os, warnings
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import joblib

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
TRAFICO_CSV = os.path.join(BASE_DIR, "data", "trafico_vehicular_huamanga.csv")
RED_CSV     = os.path.join(BASE_DIR, "data", "red_vial_huamanga_estructurado.csv")
MODELS_DIR  = os.path.join(BASE_DIR, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

SEED = 42


def load_and_prepare() -> pd.DataFrame:
    """
    Carga y une los dos datasets (tráfico + red vial) y crea variables derivadas:
      dia_semana    → número del día (0=Lunes, 6=Domingo) para que el modelo entienda el patrón semanal
      es_fin_semana → 1 si es sábado/domingo, 0 si no (el modelo trata diferente el fin de semana)
      es_festivo_n  → convierte 'Sí'/'No' a 1/0 (el modelo solo trabaja con números)
    También une la longitud y tipo de cada vía desde el CSV de red vial.
    """
    df = pd.read_csv(TRAFICO_CSV, encoding="utf-8-sig")
    rv = pd.read_csv(RED_CSV, encoding="utf-8-sig",
                     usecols=["id", "tipo_via", "longitud"])
    rv = rv.rename(columns={"id": "id_via_key"})
    rv["id_via_key"] = rv["id_via_key"].astype(str)
    df["id_via"]     = df["id_via"].astype(str)

    df = df.merge(rv, left_on="id_via", right_on="id_via_key", how="left")

    # Día de semana como número (0=Lunes)
    DIAS = {"Lunes":0,"Martes":1,"Miércoles":2,"Jueves":3,
            "Viernes":4,"Sábado":5,"Domingo":6}
    df["dia_semana"]  = df["dia"].map(DIAS).fillna(0).astype(int)
    df["es_fin_semana"] = (df["dia_semana"] >= 5).astype(int)
    df["es_festivo_n"]  = (df["es_festivo"] == "Sí").astype(int)
    df["hora"]          = pd.to_numeric(df["hora"], errors="coerce").fillna(0).astype(int)
    df["cantidad"]      = pd.to_numeric(df["cantidad"], errors="coerce").fillna(0)
    df["longitud"]      = pd.to_numeric(df["longitud"], errors="coerce").fillna(0)
    df["tipo_via"]      = df["tipo_via"].fillna("residential")

    return df


def encode_features(df: pd.DataFrame) -> tuple:
    """
    Convierte variables de texto a números y normaliza todas las variables.

    LabelEncoder: transforma texto a números enteros.
      Ejemplo: "auto"→0, "bus"→1, "camion"→2, "mototaxi"→3 ...

    StandardScaler: normaliza para que todas las variables tengan media=0 y desviación=1.
      Esto evita que variables con valores grandes (longitud en metros) dominen
      sobre variables con valores pequeños (hora: 0-23).

    Variables de entrada del modelo (X):
      hora, dia_semana, tipo_vehiculo_enc, tipo_via_enc, longitud, es_festivo_n, es_fin_semana

    Variable a predecir (y):
      cantidad → número de vehículos
    """
    le_veh  = LabelEncoder()
    le_via  = LabelEncoder()

    df["tipo_vehiculo_enc"] = le_veh.fit_transform(df["tipo_vehiculo"].astype(str))
    df["tipo_via_enc"]      = le_via.fit_transform(df["tipo_via"].astype(str))

    features = [
        "hora", "dia_semana", "tipo_vehiculo_enc", "tipo_via_enc",
        "longitud", "es_festivo_n", "es_fin_semana",
    ]
    X = df[features].values
    y = df["cantidad"].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    return X_scaled, y, le_veh, le_via, scaler, features


def main():
    print("=" * 60)
    print(" FASE 4 — MODELO PREDICTIVO")
    print("=" * 60)

    print("Cargando y preparando datos...")
    df = load_and_prepare()
    print(f"  → {len(df):,} registros preparados")

    print("Codificando features...")
    X, y, le_veh, le_via, scaler, features = encode_features(df)

    # División 80/20: el modelo aprende con el 80% y se evalúa con el 20% restante
    # que nunca vio durante el entrenamiento (datos de prueba "nuevos")
    print("Dividiendo: 80% entrenamiento / 20% prueba...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=SEED
    )
    print(f"  Entrenamiento: {len(X_train):,}  |  Prueba: {len(X_test):,}")

    print("\nEntrenando Random Forest Regressor...")
    print("  (n_estimators=200, max_depth=18 — puede tardar ~1 minuto)")
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=18,
        min_samples_split=5,
        min_samples_leaf=2,
        n_jobs=-1,
        random_state=SEED,
    )
    model.fit(X_train, y_train)
    print("  Entrenamiento completado")

    # ── Métricas de evaluación ────────────────────────────────────────────────
    # Se evalúa con los datos de prueba (que el modelo nunca vio durante entrenamiento)
    # MAE: promedio de cuántos vehículos se equivoca el modelo por predicción
    # RMSE: similar al MAE pero penaliza más los errores grandes
    # R²: qué porcentaje de la variación del tráfico explica el modelo (1.0 = perfecto)
    y_pred = model.predict(X_test)
    mae  = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2   = r2_score(y_test, y_pred)

    print()
    print("  ┌─────────────────────────────────────┐")
    print("  │         MÉTRICAS DEL MODELO         │")
    print("  ├─────────────────────────────────────┤")
    print(f"  │  MAE  (Error Absoluto Medio):  {mae:6.3f} │")
    print(f"  │  RMSE (Raíz Error Cuadrático): {rmse:6.3f} │")
    print(f"  │  R²   (Coef. Determinación):   {r2:6.4f} │")
    print("  └─────────────────────────────────────┘")

    # ── Importancia de variables ──────────────────────────────────────────────
    # El Random Forest calcula qué tanto contribuye cada variable a las predicciones.
    # Una variable con importancia 0.42 significa que explica el 42% de las decisiones del modelo.
    importancias = sorted(
        zip(features, model.feature_importances_),
        key=lambda x: x[1], reverse=True
    )
    print()
    print("  Features por importancia:")
    for nombre, imp in importancias:
        bar = "█" * int(imp * 50)
        print(f"    {nombre:<22} {imp:.4f}  {bar}")

    # ── Guardar artefactos ────────────────────────────────────────────────────
    print()
    joblib.dump(model,                os.path.join(MODELS_DIR, "modelo_trafico.pkl"))
    joblib.dump({"veh": le_veh, "via": le_via},
                                      os.path.join(MODELS_DIR, "encoder.pkl"))
    joblib.dump(scaler,               os.path.join(MODELS_DIR, "scaler.pkl"))

    # Guardar también las clases y métricas para la app
    import json
    meta = {
        "features": features,
        "tipos_vehiculo": list(le_veh.classes_),
        "tipos_via":      list(le_via.classes_),
        "metricas": {"MAE": round(mae, 4), "RMSE": round(rmse, 4), "R2": round(r2, 4)},
    }
    with open(os.path.join(MODELS_DIR, "modelo_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print("  Guardados en models/:")
    for fname in ["modelo_trafico.pkl", "encoder.pkl", "scaler.pkl", "modelo_meta.json"]:
        fpath = os.path.join(MODELS_DIR, fname)
        size  = os.path.getsize(fpath) / 1024
        print(f"    {fname:<28} {size:7.1f} KB")

    print()
    print("[OK] Fase 4 completada")


if __name__ == "__main__":
    main()
