"""
FASE 6 — Validación final del proyecto completo.

¿Qué hace este script?
  Recorre todos los componentes del proyecto y muestra un checklist con [OK] o [--]
  indicando cuáles están listos y cuáles faltan.

Verifica:
  - Datasets: que los CSV existan y tengan el número mínimo de filas esperado
  - Gráficos EDA: que los 5 PNG estén generados en la carpeta graficos/
  - Modelo: que los archivos .pkl existan y que el modelo pueda hacer una predicción de prueba
  - App y requisitos: que app.py y requirements.txt estén presentes
  - Scripts del pipeline: que todos los scripts de cada fase estén presentes

Resultado esperado: 100% de checks en verde antes de entregar el proyecto.
"""
import sys, os, csv, json
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def p(label, ok, detalle=""):
    marca = "[OK]" if ok else "[--]"
    linea = f"  {marca}  {label}"
    if detalle:
        linea += f"  ({detalle})"
    print(linea)
    return ok


def check_archivo(ruta_rel, etiqueta, min_bytes=0):
    path = os.path.join(BASE_DIR, ruta_rel)
    existe = os.path.exists(path)
    if existe and min_bytes:
        size = os.path.getsize(path)
        detalle = f"{size/1024:.0f} KB"
        return p(etiqueta, size >= min_bytes, detalle)
    return p(etiqueta, existe)


def check_csv_rows(ruta_rel, etiqueta, min_rows=1):
    path = os.path.join(BASE_DIR, ruta_rel)
    if not os.path.exists(path):
        return p(etiqueta, False, "archivo no encontrado")
    with open(path, encoding="utf-8-sig") as f:
        n = sum(1 for _ in csv.reader(f)) - 1
    return p(etiqueta, n >= min_rows, f"{n:,} filas")



def check_modelo():
    pkl = os.path.join(BASE_DIR, "models", "modelo_trafico.pkl")
    enc = os.path.join(BASE_DIR, "models", "encoder.pkl")
    scl = os.path.join(BASE_DIR, "models", "scaler.pkl")
    meta= os.path.join(BASE_DIR, "models", "modelo_meta.json")
    if not all(os.path.exists(x) for x in [pkl, enc, scl, meta]):
        return p("Modelo entrenado (modelo_trafico.pkl)", False, "falta algún archivo")
    try:
        import joblib, numpy as np
        model  = joblib.load(pkl)
        enc_d  = joblib.load(enc)
        scaler = joblib.load(scl)
        with open(meta, encoding="utf-8") as f:
            m = json.load(f)
        # Predicción de prueba
        tipos_veh = list(enc_d["veh"].classes_)
        tipos_via = list(enc_d["via"].classes_)
        tv_enc = enc_d["veh"].transform([tipos_veh[0]])[0]
        via_enc= enc_d["via"].transform([tipos_via[0]])[0]
        X = np.array([[8, 1, tv_enc, via_enc, 500.0, 0, 0]])
        X_sc = scaler.transform(X)
        pred = float(model.predict(X_sc)[0])
        r2   = m.get("metricas",{}).get("R2","N/A")
        return p("Modelo entrenado (modelo_trafico.pkl)", True,
                 f"R²={r2} | predicción prueba={pred:.2f} veh")
    except Exception as e:
        return p("Modelo entrenado (modelo_trafico.pkl)", False, str(e)[:60])


def check_graficos():
    nombres = [
        "grafico_trafico_por_hora.png",
        "grafico_top15_vias.png",
        "grafico_festivo_vs_normal.png",
        "grafico_por_tipo_vehiculo.png",
        "grafico_heatmap_hora_dia.png",
    ]
    encontrados = sum(
        1 for n in nombres
        if os.path.exists(os.path.join(BASE_DIR, "graficos", n))
    )
    return p("Gráficos EDA generados (5 archivos PNG)",
             encontrados == 5, f"{encontrados}/5 encontrados")


def main():
    print()
    print("=" * 62)
    print("  CHECKLIST FINAL — PROYECTO PREDICCIÓN DE TRÁFICO HUAMANGA")
    print("=" * 62)
    print()

    resultados = []

    # ── Datos ─────────────────────────────────────────────────────────────────
    print("DATASETS")
    resultados.append(
        check_csv_rows("data/red_vial_huamanga_estructurado.csv",
                       "Dataset red vial (7,143 vías)", min_rows=7000))
    resultados.append(
        check_csv_rows("data/trafico_vehicular_huamanga.csv",
                       "Dataset tráfico (100k+ registros)", min_rows=100_000))

    # ── Gráficos ──────────────────────────────────────────────────────────────
    print()
    print("ANÁLISIS EXPLORATORIO")
    resultados.append(check_graficos())

    # ── Modelo ────────────────────────────────────────────────────────────────
    print()
    print("MODELO PREDICTIVO")
    resultados.append(check_modelo())

    # ── App y entrega ─────────────────────────────────────────────────────────
    print()
    print("APLICACIÓN Y ENTREGA")
    resultados.append(check_archivo("app.py",          "App Streamlit (app.py)",   100))
    resultados.append(check_archivo("requirements.txt", "requirements.txt",         50))

    # ── Scripts ───────────────────────────────────────────────────────────────
    print()
    print("SCRIPTS DEL PROYECTO")
    scripts = [
        ("generar_trafico.py",      "generar_trafico.py"),
        ("eda_trafico.py",          "eda_trafico.py"),
        ("modelo_predictivo.py",    "modelo_predictivo.py"),
        ("generar_presentacion.py", "generar_presentacion.py"),
    ]
    for rel, etiq in scripts:
        resultados.append(check_archivo(rel, etiq, 500))

    # ── Resumen ───────────────────────────────────────────────────────────────
    ok_total  = sum(resultados)
    total     = len(resultados)
    pct       = ok_total / total * 100

    print()
    print("=" * 62)
    print(f"  RESULTADO FINAL:  {ok_total}/{total} checks pasados  ({pct:.0f}%)")
    if ok_total == total:
        print("  PROYECTO COMPLETO Y VALIDADO")
    else:
        pendientes = total - ok_total
        print(f"  {pendientes} item(s) pendiente(s) — revisar los marcados con [--]")
    print("=" * 62)
    print()
    print("Para levantar la app:")
    print("  streamlit run app.py")
    print()


if __name__ == "__main__":
    main()
