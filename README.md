# Sistema Predictivo de Tráfico Vehicular — Huamanga, Ayacucho

**Curso:** Investigación e Inteligencia de Negocios  
**Institución:** Escuela Superior La Pontificia — Ayacucho  
**Metodología:** CRISP-DM | **Algoritmo:** Random Forest | **R² = 0.9382**

---

## Requisitos previos

- Python 3.10 o superior  
- pip actualizado

---

## Ejecución paso a paso

### Fase 1 — Generar datos de tráfico
```cmd
python generar_trafico.py
```
Crea `data/trafico_vehicular_huamanga.csv` con 120,000+ registros.

### Fase 2 — Análisis Exploratorio (EDA)
```cmd
python eda_trafico.py
```
Genera 5 gráficos PNG en la carpeta `graficos/`.

### Fase 3 — Entrenar modelo predictivo
```cmd
python modelo_predictivo.py
```
Guarda `models/modelo_trafico.pkl`, `encoder.pkl`, `scaler.pkl`.

### Fase 4 — Levantar la app Streamlit
```cmd
streamlit run app.py
```
Abrir el navegador en: **http://localhost:8501**

### Fase 5 — Generar presentación PowerPoint
```cmd
python generar_presentacion.py
```
Crea `presentacion_trafico_huamanga.pptx`.

### Fase 6 — Validar el proyecto completo
```cmd
python validar_proyecto.py
```
Imprime un checklist con el estado de todos los componentes.

---

## Estructura de carpetas

```
Data depredicionTV/
├── data/
│   ├── red_vial_huamanga_estructurado.csv   (7,143 vías OSM)
│   └── trafico_vehicular_huamanga.csv        (120,348 registros)
├── graficos/                                 (5 gráficos PNG)
├── models/
│   ├── modelo_trafico.pkl
│   ├── encoder.pkl
│   ├── scaler.pkl
│   └── modelo_meta.json
├── app.py                    Aplicación Streamlit (4 páginas)
├── generar_trafico.py        Fase 1
├── eda_trafico.py            Fase 2
├── modelo_predictivo.py      Fase 3
├── generar_presentacion.py   Fase 5
├── validar_proyecto.py       Fase 6
└── requirements.txt
```

---

## Métricas del modelo

| Métrica | Valor |
|---------|-------|
| MAE     | 1.059 vehículos |
| RMSE    | 2.252 vehículos |
| R²      | 0.9382          |

## Páginas de la app

| Página | Descripción |
|--------|-------------|
| Dashboard General | Métricas, gráfico por hora, top 10 vías, mapa |
| Análisis por Vía | Tráfico por hora y tipo de vehículo para una vía |
| Predictor | Estima vehículos dado hora, día, vía y tipo |
| Festividades | Impacto de eventos de Ayacucho en el tráfico |
