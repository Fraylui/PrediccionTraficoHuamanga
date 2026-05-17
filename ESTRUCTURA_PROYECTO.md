# Estructura y Arquitectura del Proyecto
## Sistema Predictivo de Tráfico Vehicular — Huamanga, Ayacucho

---

## Ciclo de vida del proyecto (CRISP-DM)

CRISP-DM es la metodología estándar para proyectos de minería de datos.
Este proyecto sigue sus 6 fases de forma secuencial y cada fase tiene un script dedicado.

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CICLO CRISP-DM DEL PROYECTO                     │
├──────────┬──────────────────────────────┬───────────────────────────┤
│  Fase    │  Nombre                      │  Script / Resultado       │
├──────────┼──────────────────────────────┼───────────────────────────┤
│  1       │  Comprensión del negocio     │  (diseño del proyecto)    │
│  2       │  Comprensión de los datos    │  data/  (CSV de OSM)      │
│  3       │  Preparación de los datos    │  generar_trafico.py       │
│  4       │  Modelado                    │  modelo_predictivo.py     │
│  5       │  Evaluación                  │  eda_trafico.py           │
│  6       │  Despliegue                  │  app.py (Streamlit)       │
└──────────┴──────────────────────────────┴───────────────────────────┘
```

### Flujo de ejecución paso a paso

```
[DATOS REALES]                    [DATOS SINTÉTICOS]
red_vial_huamanga_estructurado.csv   +   generar_trafico.py
          │                                      │
          └──────────────────┬───────────────────┘
                             │
                             ▼
              trafico_vehicular_huamanga.csv
              (700,000+ registros de tráfico)
                             │
               ┌─────────────┴──────────────┐
               ▼                            ▼
        eda_trafico.py              modelo_predictivo.py
        (5 gráficos PNG)            (entrena Random Forest)
               │                            │
               ▼                            ▼
         graficos/                      models/
    5 imágenes .png               modelo_trafico.pkl
                                       encoder.pkl
                                       scaler.pkl
                                    modelo_meta.json
                                            │
                                            ▼
                                        app.py
                              ┌───────────────────────┐
                              │   App Streamlit        │
                              │   4 módulos:           │
                              │   • Dashboard          │
                              │   • Análisis por vía   │
                              │   • Predictor          │
                              │   • Festividades       │
                              └───────────────────────┘
                                            │
                         ┌──────────────────┴────────────────────┐
                         ▼                                        ▼
              generar_presentacion.py                  validar_proyecto.py
              presentacion_trafico_huamanga.pptx       checklist de componentes
```

---

## Estructura de carpetas y archivos

```
Data depredicionTV/
│
├── data/                                ← Datasets del proyecto
│   ├── red_vial_huamanga_estructurado.csv
│   └── trafico_vehicular_huamanga.csv
│
├── graficos/                            ← Gráficos generados por eda_trafico.py
│   ├── grafico_trafico_por_hora.png
│   ├── grafico_top15_vias.png
│   ├── grafico_festivo_vs_normal.png
│   ├── grafico_por_tipo_vehiculo.png
│   └── grafico_heatmap_hora_dia.png
│
├── models/                              ← Modelo entrenado y artefactos ML
│   ├── modelo_trafico.pkl
│   ├── encoder.pkl
│   ├── scaler.pkl
│   └── modelo_meta.json
│
├── app.py                               ← Aplicación Streamlit principal
├── data_engine.py                       ← Motor de datos (carga CSV + utilidades GPS)
├── model_engine.py                      ← Motor de predicciones (Random Forest)
├── nav_engine.py                        ← Motor de navegación (OSRM + Nominatim)
├── iconos.py                            ← Iconos SVG de la interfaz
│
├── generar_trafico.py                   ← Fase 1: genera el dataset de tráfico
├── eda_trafico.py                       ← Fase 2: análisis exploratorio (5 gráficos)
├── modelo_predictivo.py                 ← Fase 3: entrena el modelo Random Forest
├── generar_presentacion.py              ← Fase 5: genera presentación PowerPoint
├── validar_proyecto.py                  ← Fase 6: valida que todo esté completo
│
├── requirements.txt                     ← Dependencias de Python
├── README.md                            ← Guía de instalación y ejecución
├── CONTENIDO_PROYECTO.md                ← Informe académico completo (CRISP-DM)
└── ESTRUCTURA_PROYECTO.md               ← Este archivo
```

---

## Descripción de cada archivo

### Scripts del pipeline (ejecución en orden)

| Archivo | Fase | Qué hace | Entrada | Salida |
|---|---|---|---|---|
| `generar_trafico.py` | Fase 1 | Genera 700k+ registros de tráfico sintético combinando la red vial OSM con patrones horarios peruanos y el calendario festivo de Ayacucho | `data/red_vial_huamanga_estructurado.csv` | `data/trafico_vehicular_huamanga.csv` |
| `eda_trafico.py` | Fase 2 | Análisis Exploratorio de Datos: lee el dataset y genera 5 gráficos PNG que muestran los patrones de tráfico por hora, vía, tipo de vehículo y festividades | `data/trafico_vehicular_huamanga.csv` | `graficos/*.png` (5 archivos) |
| `modelo_predictivo.py` | Fase 3 | Entrena el modelo Random Forest Regressor con 200 árboles. Codifica variables de texto, normaliza con StandardScaler y divide en 80% entrenamiento / 20% prueba | `data/*.csv` | `models/*.pkl` + `modelo_meta.json` |
| `app.py` | Fase 4 | Aplicación web Streamlit con 4 módulos: Dashboard, Análisis por vía, Predictor de tráfico y módulo de Festividades | `data/*.csv` + `models/*.pkl` | Interfaz web en `localhost:8501` |
| `generar_presentacion.py` | Fase 5 | Genera una presentación PowerPoint (.pptx) profesional con tema oscuro usando las métricas del modelo y los resultados del proyecto | `models/modelo_meta.json` + `graficos/` | `presentacion_trafico_huamanga.pptx` |
| `validar_proyecto.py` | Fase 6 | Verifica que todos los componentes del proyecto estén correctamente generados mostrando un checklist con [OK] o [--] para cada elemento | Todos los archivos | Reporte en consola |

---

### Módulos de la aplicación (usados por app.py)

#### `data_engine.py` — Motor de datos
Centraliza el acceso a los datos. La app importa este módulo en lugar de leer los CSV directamente.

| Función | Qué hace |
|---|---|
| `cargar_trafico()` | Carga los 700k+ registros de tráfico desde CSV con caché de Streamlit |
| `cargar_red_vial()` | Carga las 7,143 vías de Huamanga con coordenadas y tipo de vía |
| `vias_con_nombre()` | Retorna una fila por vía vehicular válida (filtra peatonales y códigos de ruta) |
| `haversine()` | Calcula distancia en metros entre dos coordenadas GPS |
| `lookup_via_por_coords()` | Encuentra la vía más cercana a un punto GPS (radio máximo: 300 m) |
| `vias_vecinas()` | Lista las N vías más cercanas geográficamente a una vía dada |

#### `model_engine.py` — Motor de predicciones
Gestiona el modelo Random Forest para hacer predicciones en tiempo real.

| Función | Qué hace |
|---|---|
| `cargar_modelo()` | Carga el modelo, encoder y scaler desde `models/` (solo una vez, con caché) |
| `predecir()` | Predice la cantidad de vehículos por cada tipo para una vía/hora/día |
| `predecir_total()` | Suma la predicción de todos los tipos (o filtra por uno solo) |
| `simular_cierre()` | Simula cerrar una vía y redistribuye su tráfico a las vías alternativas |
| `nivel_trafico()` | Clasifica el tráfico: BAJO / MEDIO / ALTO / CRÍTICO con color y semáforo |

#### `nav_engine.py` — Motor de navegación
Conecta la app con OSRM y Nominatim para calcular rutas reales en Huamanga.

| Función | Qué hace |
|---|---|
| `nominatim_buscar()` | Busca un lugar en Huamanga por texto (para el autocompletado del mapa) |
| `nominatim_reverse()` | Obtiene el nombre de la calle más cercana a unas coordenadas GPS |
| `resolver_nombre_calle()` | Combina CSV local + OSRM + Nominatim para el mejor nombre posible |
| `osrm_match()` | Ajusta puntos GPS a la red vial real (Map Matching) |
| `osrm_ruta()` | Calcula ruta completa con instrucciones paso a paso en español |

#### `iconos.py` — Librería de iconos SVG
Define todos los iconos de la interfaz como cadenas SVG inline.

| Constante / Función | Qué contiene |
|---|---|
| `ICONO_DASHBOARD`, `ICONO_VIA`, etc. | Iconos del menú lateral de la app |
| `ICONO_SEMAFORO_*` | Indicadores de nivel de tráfico (verde/amarillo/naranja/rojo) |
| `ICONO_PIN_VERDE / ROJO` | Marcadores para origen y destino en el mapa |
| `ICONOS_VEH` | Diccionario `tipo_vehículo → icono SVG` para las predicciones |
| `MEDALLA` | HTML de medallas 1°/2°/3° para el ranking de vías |
| `icono_nivel()` | Retorna el semáforo SVG según el nivel de tráfico |

---

### Carpeta `data/` — Datasets

| Archivo | Descripción | Filas | Fuente |
|---|---|---|---|
| `red_vial_huamanga_estructurado.csv` | Red vial de Huamanga: nombre, tipo, longitud y coordenadas de cada vía | 7,143 | OpenStreetMap (Overpass API) |
| `trafico_vehicular_huamanga.csv` | Registros de tráfico: vía, fecha, hora, tipo de vehículo, cantidad, festividad | 700,000+ | Generado por `generar_trafico.py` |

**Columnas del dataset de tráfico:**

| Columna | Tipo | Descripción |
|---|---|---|
| `id_registro` | Número | Identificador único del registro |
| `id_via` | Texto | ID de la vía en OpenStreetMap |
| `nombre_via` | Texto | Nombre de la calle o avenida |
| `fecha` | Fecha | Fecha del registro (2024-01-01 a 2025-12-31) |
| `hora` | Número (0-23) | Hora del día |
| `tipo_vehiculo` | Texto | auto / moto / mototaxi / bus / camion / combi / bicicleta |
| `cantidad` | Número | Cantidad de vehículos contados |
| `dia` | Texto | Nombre del día de la semana |
| `es_festivo` | Sí/No | Si ese día hay festividad en Huamanga |
| `evento` | Texto | Nombre del evento festivo (o "ninguno") |

---

### Carpeta `models/` — Modelo entrenado

| Archivo | Tamaño | Descripción |
|---|---|---|
| `modelo_trafico.pkl` | ~544 MB | Modelo Random Forest serializado con joblib |
| `encoder.pkl` | Pequeño | LabelEncoder para `tipo_vehiculo` y `tipo_via` |
| `scaler.pkl` | Pequeño | StandardScaler para normalizar las 7 variables de entrada |
| `modelo_meta.json` | Pequeño | Métricas (MAE, RMSE, R²) y listas de clases para la app |

**Variables de entrada del modelo (features):**

| Variable | Descripción | Rango |
|---|---|---|
| `hora` | Hora del día | 0-23 |
| `dia_semana` | Día de la semana | 0=Lunes … 6=Domingo |
| `tipo_vehiculo_enc` | Tipo de vehículo (codificado) | 0-6 |
| `tipo_via_enc` | Tipo de vía OSM (codificado) | 0-N |
| `longitud` | Longitud de la vía en metros | 0-N |
| `es_festivo_n` | Es día festivo | 0 o 1 |
| `es_fin_semana` | Es sábado o domingo | 0 o 1 |

**Variable predicha:** `cantidad` → número de vehículos

---

### Archivos de documentación y configuración

| Archivo | Descripción |
|---|---|
| `README.md` | Guía rápida de instalación y ejecución del proyecto |
| `CONTENIDO_PROYECTO.md` | Informe académico completo siguiendo la estructura CRISP-DM |
| `ESTRUCTURA_PROYECTO.md` | Este archivo: arquitectura, ciclo de vida y descripción de componentes |
| `requirements.txt` | Lista de librerías Python necesarias para ejecutar el proyecto |

---

## Algoritmo central: Random Forest Regressor

El algoritmo elegido es **Random Forest Regressor** de la librería scikit-learn.

### ¿Cómo funciona?

```
Dataset de entrenamiento (96,278 registros)
              │
              ▼
    ┌─────────────────────────────────────────────┐
    │           RANDOM FOREST (200 árboles)        │
    │                                              │
    │  Árbol 1  →  predicción: 28 vehículos       │
    │  Árbol 2  →  predicción: 31 vehículos       │
    │  Árbol 3  →  predicción: 27 vehículos       │
    │    ...                                       │
    │  Árbol 200 → predicción: 30 vehículos       │
    │                                              │
    │     PROMEDIO DE 200 PREDICCIONES             │
    │              = 29.1 vehículos                │
    └─────────────────────────────────────────────┘
```

### Parámetros del modelo

| Parámetro | Valor | Por qué |
|---|---|---|
| `n_estimators` | 200 | 200 árboles = mayor precisión y estabilidad |
| `max_depth` | 18 | Profundidad suficiente para capturar patrones complejos |
| `min_samples_split` | 5 | Evita dividir nodos con muy pocos datos |
| `min_samples_leaf` | 2 | Cada hoja necesita mínimo 2 registros |
| `n_jobs` | -1 | Usa todos los núcleos del procesador para entrenar más rápido |
| `random_state` | 42 | Semilla fija para reproducibilidad |

### Métricas del modelo

| Métrica | Valor | Interpretación |
|---|---|---|
| **MAE** | 1.059 vehículos | En promedio el modelo se equivoca solo 1 vehículo |
| **RMSE** | 2.252 vehículos | El error típico es de 2.25 vehículos |
| **R²** | 0.9382 | El modelo explica correctamente el 93.82% de los casos |

### Importancia de cada variable

| Variable | Importancia | Interpretación |
|---|---|---|
| `hora` | 41.93% | **La más importante**: la hora del día define el tráfico |
| `tipo_vehiculo` | 21.18% | Cada tipo tiene su propio patrón horario |
| `tipo_via` | 17.04% | Las avenidas tienen más tráfico que las calles residenciales |
| `dia_semana` | 10.89% | El viernes tiene más tráfico que el domingo |
| `es_festivo` | 5.21% | Las festividades pueden triplicar el tráfico |
| `longitud` | 2.83% | Vías más largas tienden a tener más tráfico |
| `es_fin_semana` | 0.92% | Fin de semana reduce el tráfico laboral |

---

## Módulos de la aplicación Streamlit

La app tiene 4 módulos accesibles desde el menú lateral:

### Módulo 1: Dashboard General
- Métricas globales: total de registros, promedio diario, vía más transitada
- Gráfico interactivo de tráfico por hora del día
- Mapa de Huamanga con las vías coloreadas según su nivel de tráfico

### Módulo 2: Análisis por Vía
- El usuario selecciona cualquier calle de Huamanga
- Muestra el perfil de tráfico hora a hora
- Distribución por tipo de vehículo con gráficos interactivos (Plotly)

### Módulo 3: Predictor
- Entradas: hora, día de la semana, nombre de vía, tipo de vehículo
- El modelo responde en menos de 0.3 segundos
- Muestra el nivel de congestión (BAJO/MEDIO/ALTO/CRÍTICO) con semáforo visual

### Módulo 4: Festividades
- Muestra el impacto de cada festividad ayacuchana en el tráfico
- Compara días festivos vs días normales con factor multiplicador
- Incluye las 47 fechas festivas del calendario oficial de Ayacucho

---

*Proyecto académico — Escuela Superior La Pontificia, Ayacucho — 2026*
*Curso: Investigación e Inteligencia de Negocios | Metodología: CRISP-DM*
