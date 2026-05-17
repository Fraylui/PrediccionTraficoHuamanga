"""FASE 5 v4 — App Streamlit Profesional: Tráfico Vehicular Huamanga 2026."""
import os, json, warnings, math
from datetime import datetime, date, timedelta
import requests
warnings.filterwarnings("ignore")

# Módulos propios — separación de responsabilidades
from data_engine import cargar_trafico, cargar_red_vial, vias_con_nombre, haversine
from model_engine import cargar_modelo, predecir, predecir_cached, nivel_trafico, simular_cierre, TIPOS_VEHICULO as _TV_MOD
from nav_engine import nominatim_buscar, osrm_ruta

from iconos import (ICONO_DASHBOARD, ICONO_VIA, ICONO_PREDICTOR, ICONO_CALENDARIO,
                    ICONO_TIEMPO_REAL, ICONO_ZONAS, ICONO_RUTAS, ICONO_ALERTAS,
                    ICONO_PROYECCIONES, ICONO_SEMAFORO_VERDE, ICONO_SEMAFORO_AMARILLO,
                    ICONO_SEMAFORO_NARANJA, ICONO_SEMAFORO_ROJO, ICONO_FLECHA_ARRIBA,
                    ICONO_FLECHA_ABAJO, ICONO_BUSCAR, ICONO_PIN_VERDE, ICONO_PIN_ROJO,
                    ICONO_RUTA_OK, ICONO_MOTOTAXI, icono_nivel, ICONOS_VEH,
                    ICONO_RANKING, ICONO_VEHICULO, ICONO_FESTIVIDAD, MEDALLA)

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import folium
from streamlit_folium import st_folium
import streamlit as st

# Patch st.markdown: strip whitespace and collapse internal blank lines so
# CommonMark never misinterprets indented content or blank lines inside HTML
# as code blocks or paragraph separators.
import re as _re
_orig_st_markdown = st.markdown
def _st_markdown_safe(body, **kwargs):
    if kwargs.get("unsafe_allow_html") and isinstance(body, str):
        body = _re.sub(r'\n[ \t]*\n', '\n', body.strip())
    return _orig_st_markdown(body, **kwargs)
st.markdown = _st_markdown_safe

st.set_page_config(
    page_title="Tráfico Huamanga 2026",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# CSS GLOBAL
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

* { font-family: 'Inter', sans-serif !important; }
html, body, [class*="css"] { color: #EEF2FF !important; }
[data-testid="stAppViewContainer"] { background: #050A18 !important; }
[data-testid="stMain"] { background: transparent !important; }
[data-testid="block-container"] {
  padding-top: 1rem !important;
  padding-left: 2rem !important;
  padding-right: 2rem !important;
}
[data-testid="stSidebar"] {
  background: #080E1F !important;
  border-right: 1px solid #1A2744 !important;
}
[data-testid="stSidebar"] * { color: #EEF2FF !important; }
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
header    { visibility: hidden; }
.stDeployButton { display: none; }

.stButton > button {
  background: linear-gradient(135deg, #1D6AE5 0%, #4D8EF7 100%) !important;
  border: none !important; border-radius: 12px !important;
  color: white !important; font-weight: 600 !important;
  font-size: 15px !important; height: 48px !important;
  letter-spacing: 0.4px !important;
  transition: all 0.25s ease !important; width: 100% !important;
}
.stButton > button:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 25px rgba(29,106,229,0.45) !important;
}
[data-testid="stSelectbox"] > div > div,
[data-testid="stMultiSelect"] > div > div {
  background: #0D1526 !important;
  border: 1px solid #1A2744 !important;
  border-radius: 10px !important; color: #EEF2FF !important;
}
[data-baseweb="select"] { background: #0D1526 !important; }
[data-baseweb="select"] * { background: #0D1526 !important; color: #EEF2FF !important; }
[role="listbox"] { background: #0D1526 !important; border: 1px solid #1A2744 !important; border-radius: 10px !important; }
[data-testid="stSlider"] > div > div > div { background: #1D6AE5 !important; }
[data-testid="stDataFrame"] { background: #0D1526 !important; }
.nav-link:hover { background:#111D35 !important; color:#7BAAF7 !important; }
[data-testid="stMarkdownContainer"] p { color: #EEF2FF !important; }
[data-testid="stCheckbox"] label { color: #8899BB !important; }

@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.6;transform:scale(1.15)} }
@keyframes fadein { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
.metric-card {
  background: linear-gradient(135deg, rgba(13,21,38,0.95) 0%, rgba(17,29,53,0.95) 100%);
  border: 1px solid rgba(77,142,247,0.15); border-radius: 16px;
  padding: 20px 24px; animation: fadein 0.4s ease;
  transition: border-color 0.3s ease;
}
.metric-card:hover { border-color: rgba(77,142,247,0.4); }
.pulse-dot { animation: pulse 2s infinite; display:inline-block; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTES
# ══════════════════════════════════════════════════════════════════════════════
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_DIR    = os.path.join(BASE_DIR, "data")
MODELS_DIR  = os.path.join(BASE_DIR, "models")
TRAFICO_CSV = os.path.join(DATA_DIR, "trafico_vehicular_huamanga.csv")
RED_CSV     = os.path.join(DATA_DIR, "red_vial_huamanga_estructurado.csv")

TIPOS_VEHICULO = ["auto", "mototaxi", "moto", "combi", "bus", "camion", "bicicleta"]
COLOR_VEH = {
    "auto":      "#4D8EF7",
    "mototaxi":  "#FF6B6B",
    "moto":      "#F5A623",
    "combi":     "#C56EFF",
    "bus":       "#00C48C",
    "camion":    "#FFD32A",
    "bicicleta": "#67E8F9",
}
DIAS_ES   = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"]
DIAS_SEMANA = {d: i for i, d in enumerate(DIAS_ES)}

FESTIVIDADES_2026 = {
    date(2026,1,1):  ("Año Nuevo", 0.7),
    date(2026,1,6):  ("Bajada de Reyes", 1.6),
    date(2026,1,7):  ("Bajada de Reyes", 1.5),
    date(2026,1,8):  ("Bajada de Reyes", 1.5),
    date(2026,1,9):  ("Bajada de Reyes", 1.5),
    date(2026,1,20): ("San Sebastián", 1.4),
    date(2026,2,3):  ("Carnaval Ayacuchano", 1.6),
    date(2026,2,7):  ("Carnaval Ayacuchano", 1.8),
    date(2026,2,8):  ("Carnaval Ayacuchano", 1.9),
    date(2026,2,10): ("Carnaval Ayacuchano", 2.0),
    date(2026,2,11): ("Carnaval Ayacuchano", 2.2),
    date(2026,2,12): ("Carnaval Ayacuchano", 2.3),
    date(2026,2,13): ("Carnaval Ayacuchano", 2.4),
    date(2026,2,14): ("San Valentín / Carnaval", 2.8),
    date(2026,2,15): ("Carnaval Ayacuchano", 2.3),
    date(2026,2,16): ("Carnaval Ayacuchano", 2.1),
    date(2026,2,17): ("Carnaval Ayacuchano", 1.8),
    date(2026,2,18): ("Carnaval Ayacuchano", 1.6),
    date(2026,3,29): ("Domingo de Ramos", 1.8),
    date(2026,3,30): ("Semana Santa", 1.9),
    date(2026,3,31): ("Semana Santa", 2.0),
    date(2026,4,1):  ("Semana Santa", 2.0),
    date(2026,4,2):  ("Jueves Santo", 2.3),
    date(2026,4,3):  ("Viernes Santo", 2.8),
    date(2026,4,4):  ("Sábado de Gloria", 2.1),
    date(2026,4,5):  ("Domingo de Resurrección", 3.0),
    date(2026,4,6):  ("Semana Santa", 1.9),
    date(2026,4,7):  ("Semana Santa", 1.7),
    date(2026,4,19): ("Semana Aniversario Huamanga", 1.5),
    date(2026,4,20): ("Semana Aniversario Huamanga", 1.6),
    date(2026,4,21): ("Semana Aniversario Huamanga", 1.7),
    date(2026,4,22): ("Semana Aniversario Huamanga", 1.8),
    date(2026,4,23): ("Semana Aniversario Huamanga", 1.9),
    date(2026,4,24): ("Víspera Aniversario Huamanga", 2.0),
    date(2026,4,25): ("Aniversario Huamanga 486°", 2.5),
    date(2026,4,26): ("Aniversario Huamanga 486°", 1.8),
    date(2026,5,3):  ("Cruz de Mayo", 1.5),
    date(2026,5,10): ("Día de la Madre", 2.2),
    date(2026,6,4):  ("Corpus Christi", 1.5),
    date(2026,6,21): ("Día del Padre", 2.0),
    date(2026,7,27): ("Víspera Fiestas Patrias", 1.8),
    date(2026,7,28): ("Fiestas Patrias", 2.5),
    date(2026,7,29): ("Fiestas Patrias", 2.5),
    date(2026,8,24): ("Yaku Raymi", 1.4),
    date(2026,8,25): ("Yaku Raymi", 1.5),
    date(2026,9,12): ("Señor de Quinuapata", 1.8),
    date(2026,9,13): ("Señor de Quinuapata", 2.0),
    date(2026,9,14): ("Señor de Quinuapata", 2.2),
    date(2026,9,15): ("Señor de Quinuapata", 2.5),
    date(2026,9,16): ("Señor de Quinuapata", 2.0),
    date(2026,10,31):("Halloween", 1.6),
    date(2026,11,1): ("Todos los Santos", 1.8),
    date(2026,11,2): ("Día de los Difuntos", 1.8),
    date(2026,12,9): ("Batalla de Ayacucho 202°", 2.2),
    date(2026,12,24):("Nochebuena", 2.2),
    date(2026,12,25):("Navidad", 1.5),
    date(2026,12,26):("Navidad", 1.8),
    date(2026,12,31):("Nochevieja", 3.0),
}

LUGARES = {
    "Plaza Mayor de Huamanga":           {"lat":-13.1604,"lon":-74.2236,"tipo":"plaza","zona":"Centro Histórico"},
    "Universidad San Cristóbal (UNSCH)": {"lat":-13.1550,"lon":-74.2275,"tipo":"educacion","zona":"Norte"},
    "Hospital Regional de Ayacucho":     {"lat":-13.1620,"lon":-74.2190,"tipo":"salud","zona":"Centro"},
    "Hospital de Apoyo de Huamanga":     {"lat":-13.1635,"lon":-74.2210,"tipo":"salud","zona":"Centro"},
    "Terminal Terrestre de Ayacucho":    {"lat":-13.1680,"lon":-74.2150,"tipo":"transporte","zona":"Sur"},
    "Mercado Andrés Vivanco":            {"lat":-13.1610,"lon":-74.2220,"tipo":"mercado","zona":"Centro"},
    "Mercado 12 de Abril":               {"lat":-13.1590,"lon":-74.2260,"tipo":"mercado","zona":"Centro"},
    "Mercado Central de Huamanga":       {"lat":-13.1600,"lon":-74.2240,"tipo":"mercado","zona":"Centro"},
    "Catedral de Ayacucho":              {"lat":-13.1601,"lon":-74.2233,"tipo":"turistico","zona":"Centro"},
    "Templo Santo Domingo":              {"lat":-13.1598,"lon":-74.2242,"tipo":"turistico","zona":"Centro"},
    "Templo San Francisco":              {"lat":-13.1607,"lon":-74.2228,"tipo":"turistico","zona":"Centro"},
    "Museo Andrés Avelino Cáceres":      {"lat":-13.1603,"lon":-74.2238,"tipo":"turistico","zona":"Centro"},
    "Estadio Ciudad de Cumaná":          {"lat":-13.1645,"lon":-74.2180,"tipo":"deporte","zona":"Sur"},
    "Coliseo Techado de Huamanga":       {"lat":-13.1638,"lon":-74.2195,"tipo":"deporte","zona":"Sur"},
    "Aeropuerto de Ayacucho":            {"lat":-13.1548,"lon":-74.2044,"tipo":"transporte","zona":"Este"},
    "Municipalidad de Huamanga":         {"lat":-13.1604,"lon":-74.2235,"tipo":"gobierno","zona":"Centro"},
    "Gobierno Regional de Ayacucho":     {"lat":-13.1612,"lon":-74.2228,"tipo":"gobierno","zona":"Centro"},
    "BCP Ayacucho":                      {"lat":-13.1608,"lon":-74.2230,"tipo":"banco","zona":"Centro"},
    "Interbank Ayacucho":                {"lat":-13.1605,"lon":-74.2233,"tipo":"banco","zona":"Centro"},
    "Banco de la Nación Ayacucho":       {"lat":-13.1602,"lon":-74.2240,"tipo":"banco","zona":"Centro"},
    "Óvalo Los Libertadores":            {"lat":-13.1700,"lon":-74.2100,"tipo":"vial","zona":"Sur"},
    "Barrio Santa Ana":                  {"lat":-13.1570,"lon":-74.2200,"tipo":"residencial","zona":"Norte"},
    "Barrio Carmen Alto":                {"lat":-13.1520,"lon":-74.2260,"tipo":"residencial","zona":"Norte"},
    "Barrio Belén":                      {"lat":-13.1625,"lon":-74.2215,"tipo":"residencial","zona":"Sur"},
    "Barrio San Juan Bautista":          {"lat":-13.1660,"lon":-74.2170,"tipo":"residencial","zona":"Sur"},
    "Wari - Ruinas Arqueológicas":       {"lat":-13.1800,"lon":-74.1900,"tipo":"turistico","zona":"Periferia"},
    "Pampa de Quinua":                   {"lat":-13.0200,"lon":-74.1200,"tipo":"turistico","zona":"Periferia"},
    "Escuela Superior La Pontificia":    {"lat":-13.1580,"lon":-74.2230,"tipo":"educacion","zona":"Centro Norte"},
}

ZONAS_HUAMANGA = {
    "Centro Histórico": {"lat":-13.1603,"lon":-74.2236,"color":[255,107,107,180]},
    "Norte":            {"lat":-13.1530,"lon":-74.2260,"color":[77,142,247,180]},
    "Sur":              {"lat":-13.1670,"lon":-74.2175,"color":[0,196,140,180]},
    "Este":             {"lat":-13.1560,"lon":-74.2050,"color":[245,166,35,180]},
    "Oeste":            {"lat":-13.1620,"lon":-74.2310,"color":[197,110,255,180]},
}

# ══════════════════════════════════════════════════════════════════════════════
# CARGA DE DATOS Y MODELO
# ══════════════════════════════════════════════════════════════════════════════
# Las funciones cargar_trafico, cargar_red_vial, cargar_modelo, predecir,
# nivel_trafico, haversine, nominatim_buscar, osrm_ruta vienen de los módulos:
# data_engine.py  /  model_engine.py  /  nav_engine.py

# nominatim_buscar y osrm_ruta importados desde nav_engine.py

# ══════════════════════════════════════════════════════════════════════════════
# COMPONENTES UI
# ══════════════════════════════════════════════════════════════════════════════
def page_header(icon_svg, title, subtitle):
    is_svg = icon_svg.strip().startswith("<svg")
    icon_html = (f'<div style="width:44px;height:44px;display:flex;align-items:center;justify-content:center;background:rgba(77,142,247,0.1);border-radius:12px;flex-shrink:0">{icon_svg}</div>'
                 if is_svg else
                 f'<div style="font-size:2.4rem;line-height:1;flex-shrink:0">{icon_svg}</div>')
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:16px;margin-bottom:20px;animation:fadein 0.4s ease">'
        f'{icon_html}<div><div style="font-size:1.65rem;font-weight:700;color:#EEF2FF;line-height:1.2">{title}</div>'
        f'<div style="font-size:0.9rem;color:#8899BB;margin-top:4px">{subtitle}</div></div></div>'
        f'<div style="height:2px;background:linear-gradient(90deg,#1D6AE5,#4D8EF7,transparent);margin-bottom:24px;border-radius:2px"></div>',
        unsafe_allow_html=True
    )

def card(content_html, border_color="#1A2744", padding="20px 24px"):
    _html = (
        f'<div style="background:linear-gradient(135deg,rgba(13,21,38,0.97),rgba(17,29,53,0.97));'
        f'border:1px solid {border_color};border-radius:16px;padding:{padding};'
        f'animation:fadein 0.4s ease;margin-bottom:12px">'
        + content_html.strip()
        + "</div>"
    )
    st.markdown(_html, unsafe_allow_html=True)

def kpi_card(icon, valor, label, delta=None, color="#4D8EF7"):
    delta_html = ""
    if delta:
        col_d = "#00C48C" if "+" in str(delta) else "#FF4757"
        arr = "▲" if "+" in str(delta) else "▼"
        delta_html = f'<div style="font-size:0.78rem;color:{col_d};margin-top:5px;font-weight:500">{arr} {delta}</div>'
    is_svg = str(icon).strip().startswith("<svg")
    icon_html = (f'<div style="margin-bottom:10px;opacity:0.85">{icon}</div>' if is_svg
                 else f'<div style="font-size:1.5rem;margin-bottom:10px">{icon}</div>')
    st.markdown(
        f'<div class="metric-card" style="border-top:3px solid {color}40">'
        f'{icon_html}'
        f'<div style="font-size:1.9rem;font-weight:800;color:{color};line-height:1;letter-spacing:-0.5px">{valor}</div>'
        f'<div style="font-size:0.8rem;color:#8899BB;margin-top:7px;font-weight:500;text-transform:uppercase;letter-spacing:0.5px">{label}</div>'
        f'{delta_html}</div>',
        unsafe_allow_html=True
    )

def barra_progreso(valor, maximo, color):
    pct = min(100, int(valor / maximo * 100)) if maximo > 0 else 0
    return f"""<div style="background:#111D35;border-radius:4px;height:10px;overflow:hidden">
      <div style="background:{color};width:{pct}%;height:100%;border-radius:4px;
        transition:width 0.6s ease"></div></div>"""

def tema_plotly():
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0D1526",
        font=dict(family="Inter", color="#8899BB"),
        xaxis_gridcolor="#1A2744", xaxis_linecolor="#1A2744", xaxis_zerolinecolor="#1A2744",
        yaxis_gridcolor="#1A2744", yaxis_linecolor="#1A2744", yaxis_zerolinecolor="#1A2744",
    )

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
now = datetime.now()
hora_actual = now.hour

# Nivel de tráfico general actual
if 7 <= hora_actual <= 9 or 17 <= hora_actual <= 19:
    nivel_actual, color_actual = "ALTO", "#F5A623"
elif 0 <= hora_actual <= 5:
    nivel_actual, color_actual = "BAJO", "#00C48C"
elif 10 <= hora_actual <= 16:
    nivel_actual, color_actual = "MEDIO", "#FFD32A"
else:
    nivel_actual, color_actual = "MODERADO", "#4D8EF7"

pagina = st.query_params.get("page", "dashboard")

NAV_ITEMS = [
    ("dashboard",    "Dashboard General",        ICONO_DASHBOARD),
    ("via",          "Análisis por Vía",          ICONO_VIA),
    ("predictor",    "Predictor de Tráfico",      ICONO_PREDICTOR),
    ("festividades", "Festividades y Eventos",    ICONO_CALENDARIO),
    ("tiempo_real",  "Consulta en Tiempo Real",   ICONO_TIEMPO_REAL),
    ("zonas",        "Análisis por Zonas",         ICONO_ZONAS),
    ("rutas",        "Comparador de Rutas",        ICONO_RUTAS),
    ("alertas",      "Alertas y Recomendaciones", ICONO_ALERTAS),
    ("proyecciones", "Proyecciones 2026",          ICONO_PROYECCIONES),
]

with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center;padding:20px 0 16px">
      <div style="font-size:2.5rem">🚦</div>
      <div style="font-size:1.25rem;font-weight:700;
        background:linear-gradient(135deg,#4D8EF7,#1D6AE5);
        -webkit-background-clip:text;-webkit-text-fill-color:transparent;
        background-clip:text;margin-top:6px">Tráfico Huamanga</div>
      <div style="font-size:0.75rem;color:#445577;margin-top:4px">Sistema Predictivo · 2026</div>
    </div>
    <div style="height:1px;background:linear-gradient(90deg,transparent,#1D6AE5,transparent);margin-bottom:16px"></div>
    <div style="background:#0D1526;border:1px solid #1A2744;border-radius:12px;padding:12px 16px;margin-bottom:20px;text-align:center">
      <div style="font-size:0.7rem;color:#445577;text-transform:uppercase;letter-spacing:1px">Tráfico Ahora</div>
      <div style="display:flex;align-items:center;justify-content:center;gap:8px;margin-top:6px">
        <div class="pulse-dot" style="width:10px;height:10px;border-radius:50%;background:{color_actual}"></div>
        <span style="font-size:1.1rem;font-weight:700;color:{color_actual}">{nivel_actual}</span>
      </div>
      <div style="font-size:0.8rem;color:#8899BB;margin-top:4px">{now.strftime('%H:%M')} · {DIAS_ES[now.weekday()]}</div>
    </div>
    """, unsafe_allow_html=True)

    _nav_html = '<div style="display:flex;flex-direction:column;gap:2px;margin-bottom:16px">'
    for _key, _label, _icon in NAV_ITEMS:
        _active = pagina == _key
        _bg     = "background:#111D35;" if _active else ""
        _color  = "#4D8EF7" if _active else "#8899BB"
        _weight = "600" if _active else "400"
        _border = "border-left:3px solid #4D8EF7;" if _active else "border-left:3px solid transparent;"
        _nav_html += (
            f'<form action="" method="get" style="margin:0;padding:0">'
            f'<input type="hidden" name="page" value="{_key}">'
            f'<button type="submit" class="nav-link" style="'
            f'display:flex;align-items:center;gap:10px;padding:9px 12px;'
            f'border-radius:8px;font-size:0.875rem;cursor:pointer;'
            f'transition:all 0.2s;{_bg}{_border}color:{_color};font-weight:{_weight};'
            f'background:transparent;border:none;width:100%;outline:none;">'
            f'{_icon}<span>{_label}</span></button></form>'
        )
    _nav_html += '</div>'
    st.markdown(_nav_html, unsafe_allow_html=True)

    # Próximo evento festivo
    hoy = date.today()
    prox = None
    for d, (nombre, _) in sorted(FESTIVIDADES_2026.items()):
        if d >= hoy:
            prox = (d, nombre)
            break
    if prox:
        dias_faltan = (prox[0] - hoy).days
        col_prox = "#FF4757" if dias_faltan <= 3 else "#F5A623" if dias_faltan <= 7 else "#4D8EF7"
        st.markdown(f"""
        <div style="background:#0D1526;border:1px solid {col_prox}33;border-radius:12px;
          padding:12px 16px;margin-top:8px">
          <div style="font-size:0.7rem;color:#445577;text-transform:uppercase;letter-spacing:1px">Próximo Evento</div>
          <div style="font-size:0.88rem;font-weight:600;color:#EEF2FF;margin-top:6px">{prox[1]}</div>
          <div style="font-size:0.78rem;color:{col_prox};margin-top:4px">Faltan <b>{dias_faltan}</b> días · {prox[0].strftime('%d/%m/%Y')}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div style="margin-top:auto;padding-top:20px;padding-bottom:8px;border-top:1px solid #1A2744;margin-left:-8px;margin-right:-8px;padding-left:8px;padding-right:8px;margin-top:20px">
      <div style="font-size:0.65rem;color:#445577;text-align:center;line-height:1.7">
        Sistema Predictivo de Tráfico<br>
        Huamanga · Ayacucho · Perú 2026<br>
        <span style="color:#4D8EF7">v4.0 · Random Forest · R²=0.886</span>
      </div>
    </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# CARGA DE DATOS
# ══════════════════════════════════════════════════════════════════════════════
with st.spinner("Cargando datos..."):
    df      = cargar_trafico()
    rv      = cargar_red_vial()
    model, enc, scaler, meta = cargar_modelo()

# Calles más conocidas del centro histórico de Huamanga — aparecen primero
_VIAS_CENTRO_PRIO = [
    # Portales de la Plaza Mayor
    "Portal Independencia", "Portal Municipal", "Portal Unión", "Portal Constitucion",
    # Jirones del centro histórico
    "Jirón 28 de Julio", "Jirón Lima", "Jirón Asamblea", "Jirón Sucre",
    "Jirón Bellido", "Jirón Mariano Bellido", "Jirón Tres Máscaras",
    "Jirón Grau", "Jirón Miguel Grau", "Jirón San Martín",
    "Jirón Bolognesi", "Jirón Libertad", "Jirón Quinua",
    "Jirón 9 de Diciembre", "Jirón Independencia", "Jirón Cusco",
    "Jirón Ayacucho", "Jirón Arequipa", "Jirón Callao", "Jirón Tacna",
    "Jirón La Merced", "Jirón San Cristóbal", "Jirón Santa Clara",
    "Jirón Constitución", "Jirón Ramón Castilla",
    # Fechas históricas
    "28 de Julio", "2 de Mayo", "9 de Diciembre",
    # Avenidas principales
    "Avenida Independencia", "Avenida Mariscal Cáceres",
    "Avenida 9 de Diciembre", "Avenida Cusco", "Avenida Ayacucho",
    "Avenida San Martín", "Avenida Francisco Bolognesi",
    "Avenida Universitaria", "Avenida Andrés Avelino Cáceres",
    "Avenida Los Libertadores", "Avenida Victoria de Ayacucho",
    "Avenida Progreso", "Avenida Libertad Americana",
    # Personajes históricos
    "María Parado de Bellido", "José Antonio de Sucre",
]

_todas_raw = sorted(df["nombre_via"].dropna().unique().tolist())
_todas_raw = [v for v in _todas_raw if v and v != "Sin nombre"]
_centro_set = set(_VIAS_CENTRO_PRIO)
_presentes  = [v for v in _VIAS_CENTRO_PRIO if v in set(_todas_raw)]
_resto      = [v for v in _todas_raw if v not in _centro_set]
vias_lista  = _presentes + _resto

# Tipo de vía: usar el tipo vehicular de mayor jerarquía por calle (no el último row)
_TIPO_PRIO = ["motorway","trunk","primary","secondary","tertiary",
              "unclassified","residential","living_street","road","service"]
tipo_via_map: dict = {}
long_via_map: dict = {}
if "nombre_via" in rv.columns and "tipo_via" in rv.columns:
    rv_clean = rv.dropna(subset=["nombre_via"])
    for nv, grp in rv_clean.groupby("nombre_via"):
        nv_s = str(nv)
        tipos = grp["tipo_via"].dropna().tolist()
        best = next((t for t in _TIPO_PRIO if t in tipos), tipos[0] if tipos else "residential")
        tipo_via_map[nv_s] = best
        max_len = grp["longitud"].dropna().max()
        long_via_map[nv_s] = float(max_len) if pd.notna(max_len) else 500.0

# Coordenadas reales de vías + geometría completa de calles
via_coords_map: dict = {}   # via → (lat, lon) punto central
via_path_map:   dict = {}   # via → [[lon,lat], ...] geometría real de la calle

for _, _r in rv.iterrows():
    _nv = str(_r.get("nombre_via", ""))
    if not _nv or _nv in ("nan", "Sin nombre"):
        continue
    _la = _r.get("latitud");       _lo = _r.get("longitud_geo")
    if (pd.notna(_la) and pd.notna(_lo)
            and -14 < float(_la) < -13 and -75 < float(_lo) < -74):
        via_coords_map[_nv] = (float(_la), float(_lo))
    _cj = _r.get("coordenadas_json") if "coordenadas_json" in rv.columns else None
    if _cj and pd.notna(_cj):
        try:
            _pts = json.loads(_cj) if isinstance(_cj, str) else _cj
            _valid = [[float(c[0]), float(c[1])] for c in _pts
                      if -75 < float(c[0]) < -74 and -14 < float(c[1]) < -13]
            if len(_valid) >= 2:
                via_path_map[_nv] = _valid
        except Exception:
            pass

def build_route_path(lon_o, lat_o, lon_d, lat_d, via_name):
    """Construye un path realista usando la geometría real de la vía."""
    pts = via_path_map.get(via_name)
    if not pts:
        mid_lat = (lat_o + lat_d) / 2
        mid_lon = (lon_o + lon_d) / 2
        return [[lon_o, lat_o], [mid_lon, mid_lat], [lon_d, lat_d]]
    # Punto más cercano al origen y al destino dentro de la vía
    def _d2(p, q): return (p[0]-q[0])**2 + (p[1]-q[1])**2
    si = min(range(len(pts)), key=lambda i: _d2(pts[i], [lon_o, lat_o]))
    ei = min(range(len(pts)), key=lambda i: _d2(pts[i], [lon_d, lat_d]))
    seg = pts[si:ei+1] if si <= ei else pts[ei:si+1][::-1]
    if len(seg) > 40:
        step = len(seg) // 40
        seg = seg[::step]
    return [[lon_o, lat_o]] + seg + [[lon_d, lat_d]]

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 1: DASHBOARD GENERAL
# ══════════════════════════════════════════════════════════════════════════════
if pagina == "dashboard":
    page_header(ICONO_DASHBOARD, "Dashboard General", "Visión completa del tráfico vehicular en Huamanga · Ayacucho 2026")

    # KPIs
    total_reg   = len(df)
    total_veh   = int(df["cantidad"].sum())
    via_top     = df.groupby("nombre_via")["cantidad"].sum().idxmax()
    hora_pico   = df.groupby("hora")["cantidad"].sum().idxmax()

    n_vias = df["nombre_via"].nunique()
    n_tipos = df["tipo_vehiculo"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card(ICONO_DASHBOARD, f"{total_reg:,}", "Registros totales", f"+{n_vias} vías · {n_tipos} tipos", "#4D8EF7")
    with c2: kpi_card(ICONO_TIEMPO_REAL, f"{hora_pico:02d}:00h", "Hora pico del día", "Mayor flujo vehicular", "#F5A623")
    with c3: kpi_card(ICONO_VIA, via_top[:22]+"…" if len(via_top)>22 else via_top, "Vía más transitada", None, "#00C48C")
    with c4: kpi_card(ICONO_ALERTAS, nivel_actual, "Nivel ahora", now.strftime('%H:%M'), color_actual)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    col_g1, col_g2 = st.columns([3, 2])

    with col_g1:
        st.markdown('<div style="font-size:1rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Tráfico promedio por hora del día</div>', unsafe_allow_html=True)
        por_hora = df.groupby("hora")["cantidad"].mean().reset_index()
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=por_hora["hora"], y=por_hora["cantidad"],
            mode="lines+markers",
            line=dict(color="#4D8EF7", width=3, shape="spline"),
            fill="tozeroy", fillcolor="rgba(77,142,247,0.12)",
            marker=dict(size=6, color="#4D8EF7"),
            hovertemplate="<b>%{x}:00h</b><br>%{y:.1f} veh/reg<extra></extra>",
        ))
        # línea promedio
        prom = por_hora["cantidad"].mean()
        fig.add_hline(y=prom, line_dash="dot", line_color="#445577",
                      annotation_text=f"Promedio: {prom:.1f}", annotation_font_color="#8899BB")
        # picos
        for h, label in [(8,"Pico mañana"),(18,"Pico tarde")]:
            val = por_hora[por_hora["hora"]==h]["cantidad"].values
            if len(val):
                fig.add_annotation(x=h, y=val[0], text=label, showarrow=True,
                    arrowcolor="#F5A623", font=dict(color="#F5A623", size=11),
                    arrowhead=2, ax=0, ay=-30)
        fig.update_layout(**tema_plotly(), height=280,
            xaxis=dict(tickvals=list(range(0,24,2)), title="Hora"),
            yaxis_title="veh/registro")
        st.plotly_chart(fig, use_container_width=True)

    with col_g2:
        st.markdown('<div style="font-size:1rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Composición vehicular</div>', unsafe_allow_html=True)
        comp = df.groupby("tipo_vehiculo")["cantidad"].sum().reset_index()
        comp = comp[comp["tipo_vehiculo"].isin(TIPOS_VEHICULO)]
        comp["tipo_vehiculo"] = pd.Categorical(comp["tipo_vehiculo"], categories=TIPOS_VEHICULO, ordered=True)
        comp = comp.sort_values("tipo_vehiculo")
        colores_donut = [COLOR_VEH.get(t,"#4D8EF7") for t in comp["tipo_vehiculo"]]
        fig2 = go.Figure(go.Pie(
            labels=comp["tipo_vehiculo"], values=comp["cantidad"],
            hole=0.55, marker_colors=colores_donut,
            textposition="outside",
            hovertemplate="<b>%{label}</b><br>%{value:,}<br>%{percent}<extra></extra>",
        ))
        fig2.update_layout(**tema_plotly(), height=280,
            legend=dict(font=dict(color="#8899BB", size=11), x=1.02))
        fig2.update_traces(textfont=dict(color="#EEF2FF"))
        st.plotly_chart(fig2, use_container_width=True)

    # Análisis rápido — 3 tarjetas
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    ca1, ca2, ca3 = st.columns(3)

    with ca1:
        top3_vias = df.groupby("nombre_via")["cantidad"].sum().nlargest(3).reset_index()
        html = f'<div style="display:flex;align-items:center;gap:7px;font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">{ICONO_RANKING} Top 3 Vías</div>'
        for rank, (_, row) in enumerate(top3_vias.iterrows(), start=1):
            html += f'<div style="display:flex;align-items:center;margin:8px 0">{MEDALLA[rank]}<div><span style="color:#EEF2FF;font-size:0.85rem">{str(row["nombre_via"])[:26]}</span><br><span style="color:#4D8EF7;font-size:0.78rem">{int(row["cantidad"]):,} vehículos</span></div></div>'
        card(html)

    with ca2:
        top3_veh = df.groupby("tipo_vehiculo")["cantidad"].sum().nlargest(3).reset_index()
        html = f'<div style="display:flex;align-items:center;gap:7px;font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">{ICONO_VEHICULO} Top 3 Vehículos</div>'
        for _, row in top3_veh.iterrows():
            tv   = row["tipo_vehiculo"]
            col  = COLOR_VEH.get(tv, "#4D8EF7")
            html += f'<div style="margin:8px 0"><span style="color:{col};font-weight:600">■ {tv.upper()}</span><br><span style="color:#8899BB;font-size:0.78rem">{int(row["cantidad"]):,} vehículos registrados</span></div>'
        card(html)

    with ca3:
        html = f'<div style="display:flex;align-items:center;gap:7px;font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">{ICONO_FESTIVIDAD} Próximas Festividades</div>'
        count = 0
        for d, (nombre, factor) in sorted(FESTIVIDADES_2026.items()):
            if d >= hoy and count < 3:
                dias = (d - hoy).days
                col_f = "#FF4757" if factor >= 2.5 else "#F5A623" if factor >= 1.8 else "#FFD32A"
                html += f'<div style="margin:8px 0"><span style="color:{col_f};font-weight:600">{nombre[:28]}</span><br><span style="color:#445577;font-size:0.78rem">En {dias} días · {d.strftime("%d %b")} · ×{factor:.1f}</span></div>'
                count += 1
        card(html)

    # ── Top 10 vías ranking ────────────────────────────────────────────────────
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    st.markdown('<div style="font-size:1rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Top 10 vías por volumen total de tráfico</div>', unsafe_allow_html=True)

    top10_df = df.groupby("nombre_via")["cantidad"].sum().nlargest(10).reset_index()
    top10_df = top10_df.sort_values("cantidad")
    colores_top10 = []
    for _, row_t in top10_df.iterrows():
        nv_v, col_v, _ = nivel_trafico(row_t["cantidad"] / 5000)
        colores_top10.append(col_v)

    fig_top10 = go.Figure(go.Bar(
        x=top10_df["cantidad"], y=top10_df["nombre_via"],
        orientation="h",
        marker_color=colores_top10,
        text=[f"{int(v):,}" for v in top10_df["cantidad"]],
        textposition="outside", textfont=dict(color="#8899BB", size=11),
        hovertemplate="<b>%{y}</b><br>%{x:,} vehículos<extra></extra>",
    ))
    fig_top10.update_layout(
        **tema_plotly(), height=340,
        xaxis_title="Total vehículos registrados",
        yaxis=dict(tickfont=dict(size=11, color="#CDD8EE")),
        margin=dict(l=10, r=80, t=10, b=30),
    )
    st.plotly_chart(fig_top10, use_container_width=True)

    # ── Distribución horaria por día de semana ─────────────────────────────────
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        st.markdown('<div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">Promedio por día de semana</div>', unsafe_allow_html=True)
        por_dia_db = df.groupby("dia")["cantidad"].mean().reset_index()
        por_dia_db["dia"] = pd.Categorical(por_dia_db["dia"], categories=DIAS_ES, ordered=True)
        por_dia_db = por_dia_db.sort_values("dia")
        fig_dias_db = go.Figure(go.Bar(
            x=por_dia_db["dia"], y=por_dia_db["cantidad"],
            marker_color=["#FF4757" if d in ["Sábado","Domingo"] else "#4D8EF7" for d in por_dia_db["dia"]],
            hovertemplate="<b>%{x}</b><br>%{y:.1f} veh/reg<extra></extra>",
        ))
        fig_dias_db.update_layout(**tema_plotly(), height=220)
        st.plotly_chart(fig_dias_db, use_container_width=True)

    with col_h2:
        st.markdown('<div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">Vehículos por tipo — proporción</div>', unsafe_allow_html=True)
        prop_veh = df.groupby("tipo_vehiculo")["cantidad"].sum().reset_index()
        prop_veh = prop_veh[prop_veh["tipo_vehiculo"].isin(TIPOS_VEHICULO)].sort_values("cantidad", ascending=True)
        _total_veh = prop_veh["cantidad"].sum()
        prop_veh["pct"] = prop_veh["cantidad"] / _total_veh * 100
        colores_prop = [COLOR_VEH.get(t, "#4D8EF7") for t in prop_veh["tipo_vehiculo"]]
        fig_prop = go.Figure(go.Bar(
            x=prop_veh["pct"],
            y=[t.capitalize() for t in prop_veh["tipo_vehiculo"]],
            orientation="h",
            marker_color=colores_prop,
            text=[f"{p:.1f}%" for p in prop_veh["pct"]],
            textposition="outside",
            textfont=dict(color="#8899BB", size=11),
            hovertemplate="<b>%{y}</b><br>%{x:.1f}%<extra></extra>",
        ))
        fig_prop.update_layout(**tema_plotly(), height=220,
            xaxis=dict(range=[0, prop_veh["pct"].max() * 1.25], showticklabels=False, showgrid=False),
            yaxis=dict(showgrid=False),
            margin=dict(l=0, r=50, t=0, b=0),
        )
        st.plotly_chart(fig_prop, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 2: ANÁLISIS POR VÍA
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "via":
    page_header(ICONO_VIA, "Análisis por Vía", "Estadísticas detalladas por cada vía de Huamanga")

    col_sel1, col_sel2, col_sel3 = st.columns([2, 2, 1])
    with col_sel1:
        orden_via = st.selectbox("Ordenar vías por", ["Centro histórico", "Alfabético", "Mayor tráfico", "Menor tráfico"], key="via_orden")
        if orden_via == "Mayor tráfico":
            vias_ordenadas = df.groupby("nombre_via")["cantidad"].sum().sort_values(ascending=False).index.tolist()
        elif orden_via == "Menor tráfico":
            vias_ordenadas = df.groupby("nombre_via")["cantidad"].sum().sort_values(ascending=True).index.tolist()
        elif orden_via == "Alfabético":
            vias_ordenadas = sorted(vias_lista)
        else:
            vias_ordenadas = vias_lista  # Centro histórico primero (orden por defecto)
        via_sel = st.selectbox("Seleccionar vía", vias_ordenadas, key="via_analisis")
    with col_sel2:
        via_comp = st.selectbox("Comparar con otra vía (opcional)", ["— Ninguna —"] + vias_lista, key="via_comp")
    with col_sel3:
        tipo_graf = st.selectbox("Gráfico", ["Línea", "Barras"], key="via_tipo_graf")

    df_via = df[df["nombre_via"] == via_sel]

    if df_via.empty:
        st.warning("No hay datos para esta vía.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        total_v = int(df_via["cantidad"].sum())
        prom_h  = df_via.groupby("hora")["cantidad"].mean().max()
        hora_p  = df_via.groupby("hora")["cantidad"].mean().idxmax()
        veh_top_v = df_via.groupby("tipo_vehiculo")["cantidad"].sum().idxmax()

        with c1: kpi_card(ICONO_VIA, f"{total_v:,}", "Total vehículos", None, "#4D8EF7")
        with c2: kpi_card(ICONO_PROYECCIONES, f"{prom_h:.1f}", "Máx. promedio/hora", None, "#F5A623")
        with c3: kpi_card(ICONO_TIEMPO_REAL, f"{hora_p:02d}:00h", "Hora pico", None, "#00C48C")
        with c4:
            col_t = COLOR_VEH.get(veh_top_v, "#4D8EF7")
            kpi_card(ICONOS_VEH.get(veh_top_v, ICONO_VIA), veh_top_v.upper(), "Vehículo dominante", None, col_t)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # Gráfico por hora
        por_hora_v = df_via.groupby("hora")["cantidad"].mean().reset_index()
        fig = go.Figure()
        if tipo_graf == "Barras":
            fig.add_trace(go.Bar(
                x=por_hora_v["hora"], y=por_hora_v["cantidad"],
                name=via_sel[:25], marker_color="#4D8EF7",
                hovertemplate="<b>%{x}:00h</b><br>%{y:.1f} veh/reg<extra></extra>",
            ))
        else:
            fig.add_trace(go.Scatter(
                x=por_hora_v["hora"], y=por_hora_v["cantidad"],
                mode="lines+markers", name=via_sel[:25],
                line=dict(color="#4D8EF7", width=3, shape="spline"),
                fill="tozeroy", fillcolor="rgba(77,142,247,0.10)",
            ))

        if via_comp != "— Ninguna —":
            df_c = df[df["nombre_via"] == via_comp]
            if not df_c.empty:
                por_hora_c = df_c.groupby("hora")["cantidad"].mean().reset_index()
                fig.add_trace(go.Scatter(
                    x=por_hora_c["hora"], y=por_hora_c["cantidad"],
                    mode="lines+markers", name=via_comp[:25],
                    line=dict(color="#FF6B6B", width=3, shape="spline"),
                ))

        fig.update_layout(**tema_plotly(), height=300, title="Patrón horario promedio",
            xaxis=dict(tickvals=list(range(0,24,2))), yaxis_title="veh/registro")
        st.plotly_chart(fig, use_container_width=True)

        # Por tipo de vehículo
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            por_tipo = df_via.groupby("tipo_vehiculo")["cantidad"].sum().reset_index()
            por_tipo = por_tipo[por_tipo["tipo_vehiculo"].isin(TIPOS_VEHICULO)]
            por_tipo["tipo_vehiculo"] = pd.Categorical(por_tipo["tipo_vehiculo"], categories=TIPOS_VEHICULO, ordered=True)
            por_tipo = por_tipo.sort_values("tipo_vehiculo")
            colores = [COLOR_VEH.get(t,"#4D8EF7") for t in por_tipo["tipo_vehiculo"]]
            fig3 = go.Figure(go.Bar(
                x=por_tipo["tipo_vehiculo"], y=por_tipo["cantidad"],
                marker_color=colores,
                hovertemplate="<b>%{x}</b><br>%{y:,} veh<extra></extra>",
            ))
            fig3.update_layout(**tema_plotly(), height=260, title="Distribución por tipo de vehículo")
            st.plotly_chart(fig3, use_container_width=True)

        with col_t2:
            # Perfil de la vía
            tipo_v_info = tipo_via_map.get(via_sel, "residential")
            long_v_info = long_via_map.get(via_sel, 500)
            rv_row = rv[rv["nombre_via"] == via_sel].head(1)
            html = f"""
            <div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:14px">📋 Perfil de la Vía</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
              <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Tipo de vía</div>
                <div style="color:#4D8EF7;font-weight:600;margin-top:3px">{tipo_v_info}</div></div>
              <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Longitud</div>
                <div style="color:#F5A623;font-weight:600;margin-top:3px">{long_v_info:.0f} m</div></div>
              <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Registros</div>
                <div style="color:#00C48C;font-weight:600;margin-top:3px">{len(df_via):,}</div></div>
              <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Días festivos</div>
                <div style="color:#FF6B6B;font-weight:600;margin-top:3px">{len(df_via[df_via['es_festivo']=='Sí']):,}</div></div>
            </div>"""
            card(html)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 3: PREDICTOR DE TRÁFICO
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "predictor":
    page_header(ICONO_PREDICTOR, "Predictor de Tráfico", "Estima el flujo vehicular para cualquier vía, hora y condición")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        via_pred = st.selectbox("Vía", vias_lista, key="pred_via")
        hora_pred = st.slider("Hora del día", 0, 23, hora_actual, key="pred_hora",
                              format="%d:00h")
        dia_pred  = st.selectbox("Día de la semana", DIAS_ES, index=now.weekday(), key="pred_dia")
    with col_f2:
        opciones_fest = ["Día normal"] + [nombre for _, (nombre, _) in sorted(FESTIVIDADES_2026.items()) if _ > 1.0]
        opciones_fest_unique = list(dict.fromkeys(opciones_fest))
        fest_sel = st.selectbox("Condición del día", opciones_fest_unique, key="pred_fest")
        es_festivo_pred = fest_sel != "Día normal"
        if es_festivo_pred:
            st.markdown(f'<div style="background:rgba(255,71,87,0.1);border:1px solid rgba(255,71,87,0.3);border-radius:10px;padding:10px 14px;margin-top:8px"><span style="color:#FF4757">⚠️ Día festivo</span><span style="color:#8899BB;font-size:0.85rem"> — Se espera mayor tráfico</span></div>', unsafe_allow_html=True)
        clima_lluvia_pred = st.checkbox("🌧️ Condición de lluvia (reduce flujo ×0.65)", key="pred_lluvia")
        if clima_lluvia_pred:
            st.markdown('<div style="background:rgba(77,142,247,0.1);border:1px solid rgba(77,142,247,0.3);border-radius:10px;padding:8px 14px;font-size:0.82rem;color:#4D8EF7">Lluvia activa — tráfico reducido al 65%</div>', unsafe_allow_html=True)
        predecir_btn = st.button("🔮 PREDECIR TRÁFICO", key="btn_predecir")

    if predecir_btn:
        tipo_via_p = tipo_via_map.get(via_pred, "secondary")
        long_p     = long_via_map.get(via_pred, 500)
        dia_idx    = DIAS_SEMANA.get(dia_pred, 0)
        with st.spinner("Calculando predicción con Random Forest..."):
            resultados = predecir_cached(via_pred, tipo_via_p, long_p,
                                        hora_pred, dia_idx, es_festivo_pred,
                                        clima_lluvia_pred)
        total_pred  = sum(resultados.values())
        niv, col_n, em = nivel_trafico(total_pred)

        # Semáforo
        st.markdown(f"""
        <div style="text-align:center;padding:24px;background:linear-gradient(135deg,rgba(13,21,38,0.97),rgba(17,29,53,0.97));
          border:1px solid {col_n}44;border-radius:20px;margin:16px 0;animation:fadein 0.5s ease">
          <div style="font-size:4rem">{em}</div>
          <div style="font-size:3.5rem;font-weight:800;color:{col_n};line-height:1">{total_pred:.0f}</div>
          <div style="font-size:1rem;color:#8899BB;margin-top:4px">vehículos/hora · Nivel <b style="color:{col_n}">{niv}</b></div>
          <div style="font-size:0.85rem;color:#445577;margin-top:8px">{via_pred} · {dia_pred} {hora_pred:02d}:00h {'· ' + fest_sel if es_festivo_pred else ''}</div>
        </div>""", unsafe_allow_html=True)

        # Desglose por tipo de vehículo (divs, no <table> para evitar problemas de renderizado)
        max_val = max(resultados.values()) if resultados else 1
        nv_t, cv_t, _ = nivel_trafico(total_pred)

        filas_html = ""
        for tv in TIPOS_VEHICULO:
            v      = resultados.get(tv, 0)
            nv_v, cv_v, _ = nivel_trafico(v)
            col_tv = COLOR_VEH.get(tv, "#4D8EF7")
            pct    = int(v / max_val * 100) if max_val > 0 else 0
            filas_html += f"""
            <div style="display:grid;grid-template-columns:130px 90px 80px 1fr;
              align-items:center;gap:8px;padding:8px 0;border-bottom:1px solid #0D1526">
              <div><span style="color:{col_tv};font-weight:700">■</span>
                   <span style="color:#EEF2FF;font-size:0.85rem"> {tv.capitalize()}</span></div>
              <div style="text-align:right;color:#4D8EF7;font-weight:600;font-size:0.85rem">{v:.0f} veh/h</div>
              <div style="text-align:center">
                <span style="background:{cv_v}22;color:{cv_v};padding:2px 7px;
                  border-radius:6px;font-size:0.72rem;font-weight:600">{nv_v}</span>
              </div>
              <div style="background:#111D35;border-radius:4px;height:8px;overflow:hidden">
                <div style="background:{col_tv};width:{pct}%;height:100%;border-radius:4px"></div>
              </div>
            </div>"""

        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(13,21,38,0.97),rgba(17,29,53,0.97));
          border:1px solid rgba(29,106,229,0.25);border-radius:16px;padding:16px 20px;margin:12px 0">
          <div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:8px">
            Desglose por tipo de vehículo
          </div>
          <div style="display:grid;grid-template-columns:130px 90px 80px 1fr;gap:8px;
            padding:6px 0;border-bottom:1px solid #1A2744;margin-bottom:2px">
            <div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Vehículo</div>
            <div style="text-align:right;color:#445577;font-size:0.72rem;text-transform:uppercase">Estimado</div>
            <div style="text-align:center;color:#445577;font-size:0.72rem;text-transform:uppercase">Nivel</div>
            <div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Flujo</div>
          </div>
          {filas_html}
          <div style="display:grid;grid-template-columns:130px 90px 80px 1fr;
            align-items:center;gap:8px;padding:10px 0;margin-top:4px;
            border-top:1px solid #1A2744;background:rgba(77,142,247,0.06);
            border-radius:0 0 10px 10px">
            <div style="color:#EEF2FF;font-weight:700;font-size:0.88rem">TOTAL</div>
            <div style="text-align:right;color:#4D8EF7;font-weight:800;font-size:0.88rem">{total_pred:.0f} veh/h</div>
            <div style="text-align:center">
              <span style="background:{cv_t}22;color:{cv_t};padding:2px 7px;
                border-radius:6px;font-size:0.72rem;font-weight:700">{nv_t}</span>
            </div>
            <div></div>
          </div>
        </div>""", unsafe_allow_html=True)

        # Gráfico 24h
        horas_24 = list(range(24))
        vals_24  = []
        for h in horas_24:
            res_h = predecir_cached(via_pred, tipo_via_p, long_p,
                                    h, dia_idx, es_festivo_pred,
                                    clima_lluvia_pred)
            vals_24.append(sum(res_h.values()))

        fig_24 = go.Figure()
        colores_area = []
        for v in vals_24:
            if v < 20: colores_area.append("rgba(0,196,140,0.25)")
            elif v < 50: colores_area.append("rgba(255,211,42,0.25)")
            else: colores_area.append("rgba(255,71,87,0.25)")

        fig_24.add_trace(go.Scatter(
            x=horas_24, y=vals_24, mode="lines",
            line=dict(color="#4D8EF7", width=3, shape="spline"),
            fill="tozeroy", fillcolor="rgba(77,142,247,0.12)",
            name="Total vehículos",
            hovertemplate="<b>%{x}:00h</b><br>%{y:.0f} veh/hora<extra></extra>",
        ))
        fig_24.add_vline(x=hora_pred, line_color="#F5A623", line_dash="dash",
                         annotation_text=f"{hora_pred}:00h", annotation_font_color="#F5A623")
        fig_24.add_hrect(y0=0,  y1=20, fillcolor="rgba(0,196,140,0.06)",  line_width=0)
        fig_24.add_hrect(y0=20, y1=50, fillcolor="rgba(255,211,42,0.06)", line_width=0)
        fig_24.add_hrect(y0=50, y1=max(vals_24)*1.1+1, fillcolor="rgba(255,71,87,0.06)", line_width=0)
        fig_24.update_layout(**tema_plotly(), height=260,
            title=f"Predicción 24h — {via_pred[:35]}",
            xaxis=dict(tickvals=list(range(0,24,2))), yaxis_title="veh/hora")
        st.plotly_chart(fig_24, use_container_width=True)

        # Interpretación
        hist = df[(df["nombre_via"]==via_pred) & (df["hora"]==hora_pred)]["cantidad"].mean()
        diff_pct = ((total_pred - hist) / hist * 100) if hist > 0 else 0
        signo = "mayor" if diff_pct >= 0 else "menor"
        evento_txt = f" Ten en cuenta que hoy es **{fest_sel}**, se espera más tráfico de lo normal." if es_festivo_pred else ""
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(13,21,38,0.97),rgba(17,29,53,0.97));
          border:1px solid #1A2744;border-radius:16px;padding:18px 22px;margin-top:4px">
          <div style="font-size:0.85rem;color:#8899BB;line-height:1.7">
            Para <b style="color:#EEF2FF">{via_pred}</b> el <b style="color:#EEF2FF">{dia_pred}</b> a las
            <b style="color:#EEF2FF">{hora_pred:02d}:00h</b> se estiman
            <b style="color:{col_n}">{total_pred:.0f} vehículos/hora</b> con nivel de tráfico
            <b style="color:{col_n}">{niv}</b>.{evento_txt}
            Esta predicción es <b style="color:{'#FF4757' if diff_pct>0 else '#00C48C'}">{abs(diff_pct):.0f}% {signo}</b> al promedio histórico de esta vía en este horario.
          </div>
        </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 4: FESTIVIDADES Y EVENTOS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "festividades":
    page_header(ICONO_CALENDARIO, "Festividades y Eventos", "Calendario de eventos que afectan el tráfico en Huamanga 2026")

    # Tabla de festividades
    rows = []
    for d, (nombre, factor) in sorted(FESTIVIDADES_2026.items()):
        dias_f = (d - hoy).days
        niv = "CRÍTICO" if factor >= 2.5 else "ALTO" if factor >= 1.8 else "MEDIO" if factor >= 1.4 else "BAJO"
        col = "#FF4757" if factor >= 2.5 else "#F5A623" if factor >= 1.8 else "#FFD32A" if factor >= 1.4 else "#00C48C"
        estado = "Pasó" if dias_f < 0 else f"En {dias_f}d"
        rows.append({"Fecha": d.strftime("%d/%m/%Y"), "Evento": nombre,
                     "Factor": f"×{factor:.1f}", "Impacto": niv, "Estado": estado})
    df_fest = pd.DataFrame(rows)

    # Gráfico de impacto por mes
    meses_data = {}
    for d, (nombre, factor) in FESTIVIDADES_2026.items():
        m = d.month
        meses_data[m] = max(meses_data.get(m, 1.0), factor)

    fig_mes = go.Figure(go.Bar(
        x=["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
        y=[meses_data.get(m, 1.0) for m in range(1,13)],
        marker_color=["#FF4757" if meses_data.get(m,1)>=2.5 else "#F5A623" if meses_data.get(m,1)>=1.8 else "#FFD32A" if meses_data.get(m,1)>=1.4 else "#00C48C" for m in range(1,13)],
        hovertemplate="<b>%{x}</b><br>Factor máx: %{y:.1f}×<extra></extra>",
    ))
    fig_mes.add_hline(y=1.0, line_dash="dot", line_color="#445577", annotation_text="Día normal")
    fig_mes.update_layout(**tema_plotly(), height=240, title="Factor de impacto máximo por mes",
        yaxis_title="Factor de tráfico")
    st.plotly_chart(fig_mes, use_container_width=True)

    # KPIs rápidos
    total_fest  = len(FESTIVIDADES_2026)
    criticos    = sum(1 for _, (_, f) in FESTIVIDADES_2026.items() if f >= 2.5)
    max_factor  = max(f for _, (_, f) in FESTIVIDADES_2026.items())
    mes_mas     = max(range(1,13), key=lambda m: sum(1 for d in FESTIVIDADES_2026 if d.month == m))
    meses_names = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]
    cf1, cf2, cf3, cf4 = st.columns(4)
    with cf1: kpi_card(ICONO_CALENDARIO, str(total_fest), "Días con evento", None, "#4D8EF7")
    with cf2: kpi_card(ICONO_ALERTAS, str(criticos), "Días críticos (≥×2.5)", None, "#FF4757")
    with cf3: kpi_card(ICONO_PROYECCIONES, f"×{max_factor:.1f}", "Factor máximo (Nochevieja)", None, "#F5A623")
    with cf4: kpi_card(ICONO_CALENDARIO, meses_names[mes_mas-1], "Mes más festivo", None, "#C56EFF")

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    st.markdown('<div style="font-size:0.95rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">Calendario completo 2026</div>', unsafe_allow_html=True)

    # Filtro
    col_ff1, col_ff2 = st.columns([2, 2])
    with col_ff1:
        filtro_mes_f = st.selectbox("Filtrar por mes", ["Todos"] + ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"], key="fest_mes")
    with col_ff2:
        filtro_imp_f = st.selectbox("Filtrar por impacto", ["Todos","CRÍTICO","ALTO","MEDIO","BAJO"], key="fest_imp")

    meses_num = {m:i+1 for i,m in enumerate(["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"])}

    html_tabla = """
    <div style="background:rgba(13,21,38,0.95);border:1px solid #1A2744;border-radius:14px;overflow:hidden">
    <div style="display:grid;grid-template-columns:110px 1fr 70px 80px 70px;gap:0;
      padding:10px 16px;border-bottom:1px solid #1A2744;background:rgba(29,106,229,0.08)">
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.8px">Fecha</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.8px">Evento</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.8px;text-align:center">Factor</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.8px;text-align:center">Impacto</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.8px;text-align:right">Estado</div>
    </div>"""

    for d, (nombre, factor) in sorted(FESTIVIDADES_2026.items()):
        dias_f = (d - hoy).days
        niv_f  = "CRÍTICO" if factor >= 2.5 else "ALTO" if factor >= 1.8 else "MEDIO" if factor >= 1.4 else "BAJO"
        col_f  = "#FF4757" if factor >= 2.5 else "#F5A623" if factor >= 1.8 else "#FFD32A" if factor >= 1.4 else "#00C48C"
        estado_f = "Hoy" if dias_f == 0 else f"En {dias_f}d" if dias_f > 0 else f"Hace {-dias_f}d"
        col_est  = "#00C48C" if dias_f == 0 else "#4D8EF7" if dias_f > 0 else "#445577"

        if filtro_mes_f != "Todos" and d.month != meses_num.get(filtro_mes_f, 0):
            continue
        if filtro_imp_f != "Todos" and niv_f != filtro_imp_f:
            continue

        bg_row = "rgba(255,71,87,0.05)" if dias_f == 0 else "transparent"
        html_tabla += f"""
        <div style="display:grid;grid-template-columns:110px 1fr 70px 80px 70px;gap:0;
          padding:9px 16px;border-bottom:1px solid #080E1F;background:{bg_row};
          transition:background 0.2s">
          <div style="color:#8899BB;font-size:0.8rem">{d.strftime('%d/%m/%Y')}</div>
          <div style="color:#EEF2FF;font-size:0.8rem;font-weight:{'600' if dias_f==0 else '400'}">{nombre}</div>
          <div style="text-align:center">
            <span style="background:{col_f}22;color:{col_f};padding:2px 8px;border-radius:6px;font-size:0.75rem;font-weight:700">×{factor:.1f}</span>
          </div>
          <div style="text-align:center">
            <span style="background:{col_f}15;color:{col_f};padding:2px 8px;border-radius:6px;font-size:0.72rem">{niv_f}</span>
          </div>
          <div style="text-align:right;color:{col_est};font-size:0.78rem;font-weight:500">{estado_f}</div>
        </div>"""

    html_tabla += "</div>"
    st.markdown(html_tabla, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 5: CONSULTA EN TIEMPO REAL
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "tiempo_real":
    page_header(ICONO_TIEMPO_REAL, "Consulta en Tiempo Real", "Simula el tráfico actual o en cualquier momento del año 2026")

    # Header animado
    st.markdown(f"""
    <div style="background:linear-gradient(135deg,rgba(29,106,229,0.15),rgba(77,142,247,0.08));
      border:1px solid rgba(77,142,247,0.2);border-radius:16px;padding:16px 24px;
      display:flex;justify-content:space-between;align-items:center;margin-bottom:20px">
      <div>
        <div style="font-size:2rem;font-weight:800;color:#EEF2FF;font-family:'JetBrains Mono',monospace">{now.strftime('%H:%M')}</div>
        <div style="color:#8899BB;font-size:0.9rem">{DIAS_ES[now.weekday()]} {now.strftime('%d de %B de %Y')}</div>
      </div>
      <div style="text-align:right">
        <div style="display:flex;align-items:center;gap:8px;justify-content:flex-end">
          <div class="pulse-dot" style="width:12px;height:12px;border-radius:50%;background:{color_actual}"></div>
          <span style="font-size:1.2rem;font-weight:700;color:{color_actual}">{nivel_actual}</span>
        </div>
        <div style="color:#445577;font-size:0.8rem;margin-top:4px">Estado general del tráfico</div>
      </div>
    </div>""", unsafe_allow_html=True)

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        opciones_sim = ["Día normal"] + list(dict.fromkeys([n for _,(n,f) in sorted(FESTIVIDADES_2026.items()) if f > 1.0]))
        sim_fest = st.selectbox("Simula el tráfico en 2026", opciones_sim, key="sim_fest")
    with col_s2:
        sim_hora = st.slider("Hora", 0, 23, hora_actual, key="sim_hora")
    with col_s3:
        sim_dia  = st.selectbox("Día", DIAS_ES, index=now.weekday(), key="sim_dia")

    es_fest_sim = sim_fest != "Día normal"

    # Top 20 vías
    dia_idx_sim = DIAS_SEMANA.get(sim_dia, 0)
    df_hora_sim = df[df["hora"] == sim_hora]
    top20 = df_hora_sim.groupby("nombre_via").agg(
        total=("cantidad","sum"),
        mototaxis=("cantidad", lambda x: x[df_hora_sim.loc[x.index,"tipo_vehiculo"]=="mototaxi"].sum() if "mototaxi" in df_hora_sim.loc[x.index,"tipo_vehiculo"].values else 0)
    ).nlargest(20, "total").reset_index()

    # Estadísticas rápidas de la hora simulada
    if len(top20):
        total_hora = int(top20["total"].sum())
        nivel_hora, color_hora, _ = nivel_trafico(top20["total"].mean() / 10)
        via_top_hora = top20.iloc[-1]["nombre_via"]
        col_rt1, col_rt2, col_rt3, col_rt4 = st.columns(4)
        with col_rt1: kpi_card(ICONO_VIA, str(len(top20)), "Vías monitoreadas", None, "#4D8EF7")
        with col_rt2: kpi_card(ICONO_TIEMPO_REAL, f"{total_hora:,}", f"Total veh en hora {sim_hora:02d}h", None, "#F5A623")
        with col_rt3: kpi_card(ICONO_ALERTAS, nivel_hora, "Nivel promedio", None, color_hora)
        with col_rt4: kpi_card(ICONO_VIA, via_top_hora[:18]+"…" if len(via_top_hora)>18 else via_top_hora, "Vía más cargada", None, "#00C48C")
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    max_val_t = top20["total"].max() if len(top20) else 1
    html_t = """
    <div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Top 20 vías — flujo estimado en la hora seleccionada</div>
    <div style="display:grid;grid-template-columns:30px 1fr 90px 85px 75px 1fr;gap:0;
      padding:8px 12px;border-bottom:1px solid #1A2744;background:rgba(29,106,229,0.06)">
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase">#</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase">Vía</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:right">Vehículos</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:right">Mototaxis</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:center">Nivel</div>
      <div style="color:#445577;font-size:0.7rem;text-transform:uppercase">Flujo</div>
    </div>"""
    for rank, (_, row) in enumerate(top20.iterrows(), 1):
        niv_r, col_r, _ = nivel_trafico(row["total"] / 10)
        pct_r = int(row["total"] / max_val_t * 100)
        mt_val = int(row.get("mototaxis", 0))
        bg_row = "rgba(255,71,87,0.04)" if row["total"] == top20["total"].max() else "transparent"
        html_t += f"""
        <div style="display:grid;grid-template-columns:30px 1fr 90px 85px 75px 1fr;gap:0;
          padding:8px 12px;border-bottom:1px solid #080E1F;background:{bg_row};align-items:center">
          <div style="color:#445577;font-size:0.78rem">{rank}</div>
          <div style="color:#EEF2FF;font-size:0.81rem">{str(row['nombre_via'])[:32]}</div>
          <div style="text-align:right;color:#4D8EF7;font-weight:600;font-size:0.81rem">{int(row['total']):,}</div>
          <div style="text-align:right;color:#FF6B6B;font-size:0.81rem">{mt_val:,}</div>
          <div style="text-align:center">
            <span style="background:{col_r}22;color:{col_r};padding:2px 6px;border-radius:5px;font-size:0.7rem;font-weight:600">{niv_r}</span>
          </div>
          <div style="background:#111D35;border-radius:3px;height:6px;overflow:hidden">
            <div style="background:{col_r};width:{pct_r}%;height:100%;border-radius:3px"></div>
          </div>
        </div>"""
    card(html_t, border_color="#1A2744")

    # ── Toggle de tipo de vehículo ────────────────────────────────────────────
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    col_tog1, col_tog2 = st.columns([2, 2])
    with col_tog1:
        filtro_veh_tr = st.radio(
            "Filtrar mapa de calor por",
            ["Vista General", "Solo Mototaxis", "Solo Autos", "Solo Buses", "Solo Motos"],
            horizontal=True, key="filtro_veh_tr"
        )
    with col_tog2:
        clima_lluvia_tr = st.checkbox("🌧️ Simular lluvia", key="tr_lluvia")
        if clima_lluvia_tr:
            st.markdown('<span style="color:#4D8EF7;font-size:0.8rem">Factor ×0.65 aplicado</span>', unsafe_allow_html=True)

    _mapa_veh_filter = {
        "Vista General": None, "Solo Mototaxis": "mototaxi",
        "Solo Autos": "auto", "Solo Buses": "bus", "Solo Motos": "moto",
    }.get(filtro_veh_tr)

    st.markdown("""
    <div style="color:#4D8EF7;font-size:0.78rem;font-weight:700;text-transform:uppercase;
      letter-spacing:0.8px;margin-bottom:8px">Mapa — intensidad de tráfico por vía</div>""",
      unsafe_allow_html=True)

    # Recalcular valores del mapa con filtro de vehículo
    _top20_vias = top20["nombre_via"].tolist()
    m_tr = folium.Map(location=[-13.1603, -74.2236], zoom_start=13,
                      tiles="OpenStreetMap", control_scale=True)
    max_tr = top20["total"].max() if len(top20) else 1

    for _, row_tr in top20.iterrows():
        coords_tr = via_coords_map.get(row_tr["nombre_via"])
        if not coords_tr:
            continue
        lat_tr, lon_tr = coords_tr

        if _mapa_veh_filter:
            # Predecir solo el tipo de vehículo seleccionado
            _tv_r  = tipo_via_map.get(row_tr["nombre_via"], "secondary")
            _lv_r  = long_via_map.get(row_tr["nombre_via"], 500)
            _res_r = predecir_cached(row_tr["nombre_via"], _tv_r, _lv_r,
                                     sim_hora, dia_idx_sim, es_fest_sim, clima_lluvia_tr)
            val_tr = _res_r.get(_mapa_veh_filter, 0)
            max_ref = max(1, max(
                predecir_cached(v, tipo_via_map.get(v,"secondary"),
                                long_via_map.get(v,500), sim_hora, dia_idx_sim,
                                es_fest_sim, clima_lluvia_tr).get(_mapa_veh_filter, 0)
                for v in _top20_vias[:5]
            ))
            p_tr = val_tr / max_ref
            tooltip_extra = f" ({_mapa_veh_filter.capitalize()}: {val_tr:.0f})"
        else:
            val_tr  = row_tr["total"] * (0.65 if clima_lluvia_tr else 1.0)
            p_tr    = val_tr / max_tr
            tooltip_extra = f""

        if p_tr < 0.25:   hex_tr = "#00C48C"
        elif p_tr < 0.55: hex_tr = "#FFD32A"
        elif p_tr < 0.80: hex_tr = "#F5A623"
        else:              hex_tr = "#FF4757"
        niv_tr, _, _ = nivel_trafico(val_tr / 10)
        folium.CircleMarker(
            location=[lat_tr, lon_tr],
            radius=max(5, min(22, 5 + p_tr * 17)),
            color=hex_tr, fill=True, fill_color=hex_tr, fill_opacity=0.80, weight=1.5,
            popup=folium.Popup(
                f"<b>{row_tr['nombre_via']}</b><br>"
                f"Vehículos ({sim_hora:02d}h): <b>{val_tr:.0f}</b>{tooltip_extra}<br>"
                f"Nivel: <b>{niv_tr}</b>",
                max_width=240,
            ),
            tooltip=f"{row_tr['nombre_via']}: {val_tr:.0f} veh — {niv_tr}{tooltip_extra}",
        ).add_to(m_tr)

    st_folium(m_tr, use_container_width=True, height=480, key="map_tr")
    st.markdown("""
    <div style="display:flex;gap:16px;margin-top:6px;flex-wrap:wrap;font-size:0.78rem;color:#8899BB">
      <span><span style="color:#00C48C">●</span> Bajo</span>
      <span><span style="color:#FFD32A">●</span> Medio</span>
      <span><span style="color:#F5A623">●</span> Alto</span>
      <span><span style="color:#FF4757">●</span> Crítico</span>
    </div>""", unsafe_allow_html=True)

    # ── SIMULADOR DE CIERRES ────────────────────────────────────────────────────
    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="height:2px;background:linear-gradient(90deg,#FF4757,rgba(255,71,87,0.1));
      margin-bottom:20px;border-radius:2px"></div>
    <div style="font-size:1.15rem;font-weight:700;color:#EEF2FF;margin-bottom:4px">
      🚧 Simulador de Cierres / Eventos
    </div>
    <div style="font-size:0.85rem;color:#8899BB;margin-bottom:16px">
      Simula el cierre de una vía (procesión, obras, accidente) y visualiza el desvío de tráfico hacia vías alternas.
    </div>""", unsafe_allow_html=True)

    col_sim1, col_sim2 = st.columns([2, 1])
    with col_sim1:
        via_cerrada_sel = st.selectbox("Vía a cerrar", vias_lista, key="sim_via_cerrada",
                                        help="Selecciona la vía que se bloqueará en la simulación")
    with col_sim2:
        n_alternas = st.slider("Número de vías alternas", 2, 6, 4, key="sim_n_alternas")

    btn_simular = st.button("🚧 SIMULAR CIERRE", key="btn_simular_cierre", use_container_width=True)

    if btn_simular:
        with st.spinner("Calculando desvío de tráfico..."):
            from data_engine import vias_vecinas
            _tv_c  = tipo_via_map.get(via_cerrada_sel, "secondary")
            _lv_c  = long_via_map.get(via_cerrada_sel, 500)
            _alternas = vias_vecinas(via_cerrada_sel, n=n_alternas)
            _resultado = simular_cierre(
                model, enc, scaler,
                via_cerrada_sel, _tv_c, _lv_c,
                sim_hora, dia_idx_sim, es_fest_sim,
                _alternas, clima_lluvia=clima_lluvia_tr
            )
        st.session_state["sim_resultado"] = _resultado
        st.session_state["sim_via_label"] = via_cerrada_sel
        st.session_state["sim_hora_label"] = sim_hora
        st.session_state["sim_dia_label"] = sim_dia

    _resultado = st.session_state.get("sim_resultado")
    _sim_via_label = st.session_state.get("sim_via_label", via_cerrada_sel)
    _sim_hora_label = st.session_state.get("sim_hora_label", sim_hora)
    _sim_dia_label = st.session_state.get("sim_dia_label", sim_dia)

    if _resultado:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(255,71,87,0.1),rgba(13,21,38,0.97));
          border:1px solid rgba(255,71,87,0.4);border-radius:16px;padding:16px 22px;margin:12px 0">
          <div style="color:#FF4757;font-weight:700;font-size:0.95rem;margin-bottom:6px">
            🚧 VÍA CERRADA: {_sim_via_label}
          </div>
          <div style="color:#8899BB;font-size:0.85rem">
            Tráfico original absorbido: <b style="color:#FF4757">{_resultado['original']:.0f} veh/hora</b>
            · {_sim_hora_label:02d}:00h · {_sim_dia_label}
          </div>
        </div>""", unsafe_allow_html=True)

        if _resultado["alternas"]:
            html_alt = """<div style="font-size:0.88rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">
                Redistribución hacia vías alternas</div>
            <div style="display:grid;grid-template-columns:1fr 100px 120px 100px 80px;gap:0;
              padding:7px 12px;border-bottom:1px solid #1A2744;background:rgba(29,106,229,0.06)">
              <div style="color:#445577;font-size:0.7rem;text-transform:uppercase">Vía alterna</div>
              <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:right">Distancia</div>
              <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:right">Tráfico base</div>
              <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:right">Con desvío</div>
              <div style="color:#445577;font-size:0.7rem;text-transform:uppercase;text-align:center">Incremento</div>
            </div>"""
            for alt in _resultado["alternas"]:
                inc_col = "#FF4757" if alt["incremento_pct"] > 50 else "#F5A623" if alt["incremento_pct"] > 25 else "#FFD32A"
                html_alt += f"""
                <div style="display:grid;grid-template-columns:1fr 100px 120px 100px 80px;gap:0;
                  padding:8px 12px;border-bottom:1px solid #080E1F;align-items:center">
                  <div style="color:#EEF2FF;font-size:0.82rem">{alt['nombre_via'][:35]}</div>
                  <div style="text-align:right;color:#445577;font-size:0.8rem">{alt['dist_m']:.0f} m</div>
                  <div style="text-align:right;color:#4D8EF7;font-size:0.82rem">{alt['trafico_base']:.0f} veh/h</div>
                  <div style="text-align:right;color:#F5A623;font-size:0.82rem;font-weight:600">{alt['trafico_con_desvio']:.0f} veh/h</div>
                  <div style="text-align:center">
                    <span style="background:{inc_col}22;color:{inc_col};padding:2px 7px;
                      border-radius:6px;font-size:0.72rem;font-weight:700">+{alt['incremento_pct']:.0f}%</span>
                  </div>
                </div>"""
            card(html_alt, border_color="rgba(255,71,87,0.3)")

            # Mini mapa con el cierre y las alternas
            m_cierre = folium.Map(location=[-13.1603, -74.2236], zoom_start=14,
                                  tiles="OpenStreetMap")
            # Marcador de vía cerrada (rojo)
            _coords_c = via_coords_map.get(_sim_via_label)
            if _coords_c:
                folium.CircleMarker(
                    location=list(_coords_c), radius=14,
                    color="#FF4757", fill=True, fill_color="#FF4757", fill_opacity=0.9, weight=2,
                    tooltip=f"🚧 CERRADA: {_sim_via_label}",
                    popup=folium.Popup(f"<b>🚧 CERRADA</b><br>{_sim_via_label}<br>Tráfico perdido: {_resultado['original']:.0f} veh/h", max_width=220),
                ).add_to(m_cierre)
            # Marcadores de vías alternas (naranja/verde según incremento)
            for alt in _resultado["alternas"]:
                _coords_a = via_coords_map.get(alt["nombre_via"])
                if _coords_a:
                    _col_a = "#FF4757" if alt["incremento_pct"] > 50 else "#F5A623"
                    folium.CircleMarker(
                        location=list(_coords_a), radius=10,
                        color=_col_a, fill=True, fill_color=_col_a, fill_opacity=0.8, weight=2,
                        tooltip=f"↗ {alt['nombre_via']}: +{alt['incremento_pct']:.0f}%",
                        popup=folium.Popup(
                            f"<b>↗ ALTERNA: {alt['nombre_via']}</b><br>"
                            f"Base: {alt['trafico_base']:.0f} → Con desvío: {alt['trafico_con_desvio']:.0f} veh/h<br>"
                            f"Incremento: +{alt['incremento_pct']:.0f}%", max_width=240
                        ),
                    ).add_to(m_cierre)
            st_folium(m_cierre, use_container_width=True, height=360, key="map_cierre")

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 6: ANÁLISIS POR ZONAS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "zonas":
    page_header(ICONO_ZONAS, "Análisis por Zonas", "Distribución geográfica del tráfico en Huamanga")

    # Construir mapa con puntos coloreados por nivel de tráfico
    trafico_via_z = df.groupby("nombre_via")["cantidad"].sum().reset_index()

    rv_geo = rv.copy()
    if "latitud" in rv_geo.columns and "longitud_geo" in rv_geo.columns:
        rv_geo = rv_geo[
            rv_geo["latitud"].between(-14, -13) &
            rv_geo["longitud_geo"].between(-75, -74)
        ].copy()
        rv_geo = rv_geo.merge(trafico_via_z, on="nombre_via", how="left")
        rv_geo["cantidad"] = rv_geo["cantidad"].fillna(0)
        _max_c = rv_geo["cantidad"].max() or 1

        def _color_via(c):
            p = c / _max_c
            if p < 0.20: return [0, 196, 140, 170]
            if p < 0.50: return [255, 211, 42, 190]
            if p < 0.80: return [245, 166, 35, 210]
            return              [255, 71, 87, 230]

        rv_geo["_color"] = rv_geo["cantidad"].apply(_color_via)
        rv_geo["_radio"] = (rv_geo["cantidad"] / _max_c * 70 + 20).clip(20, 90)

        def _rgba_to_hex(rgba):
            return "#{:02x}{:02x}{:02x}".format(int(rgba[0]), int(rgba[1]), int(rgba[2]))

        m_zonas = folium.Map(
            location=[-13.1603, -74.2200],
            zoom_start=13,
            tiles="OpenStreetMap",
            control_scale=True,
        )

        # Círculos de tráfico por vía
        for _, row in rv_geo.head(800).iterrows():
            lat_r = row.get("latitud")
            lon_r = row.get("longitud_geo")
            if pd.isna(lat_r) or pd.isna(lon_r):
                continue
            c = float(row["cantidad"])
            p = c / _max_c
            if p < 0.20:   hex_c = "#00C48C"
            elif p < 0.50: hex_c = "#FFD32A"
            elif p < 0.80: hex_c = "#F5A623"
            else:          hex_c = "#FF4757"
            radius = max(4, min(18, 4 + p * 14))
            folium.CircleMarker(
                location=[lat_r, lon_r],
                radius=radius,
                color=hex_c,
                fill=True,
                fill_color=hex_c,
                fill_opacity=0.72,
                weight=1,
                popup=folium.Popup(
                    f"<b>{row['nombre_via']}</b><br>Vehículos: {int(c):,}",
                    max_width=230,
                ),
                tooltip=f"{row['nombre_via']}: {int(c):,} veh",
            ).add_to(m_zonas)

        # Zonas delimitadas
        for zn, zi in ZONAS_HUAMANGA.items():
            hex_z = _rgba_to_hex(zi["color"]) if "color" in zi else "#4D8EF7"
            folium.Circle(
                location=[zi["lat"], zi["lon"]],
                radius=350,
                color=hex_z,
                fill=True,
                fill_color=hex_z,
                fill_opacity=0.10,
                weight=1.5,
                popup=folium.Popup(f"<b>{zn}</b>", max_width=150),
                tooltip=zn,
            ).add_to(m_zonas)
            folium.Marker(
                location=[zi["lat"], zi["lon"]],
                icon=folium.DivIcon(
                    html=(f'<div style="font-size:11px;font-weight:700;color:{hex_z};'
                          f'text-shadow:0 0 4px #000,0 0 4px #000;white-space:nowrap">{zn}</div>'),
                    icon_size=(140, 20),
                    icon_anchor=(70, 10),
                ),
            ).add_to(m_zonas)

        st_folium(m_zonas, use_container_width=True, height=500, key="map_zonas")

        # Leyenda del mapa
        st.markdown("""
        <div style="display:flex;gap:16px;margin-top:6px;margin-bottom:16px;flex-wrap:wrap;font-size:0.78rem;color:#8899BB">
          <span><span style="color:#00C48C">●</span> Bajo tráfico</span>
          <span><span style="color:#FFD32A">●</span> Tráfico medio</span>
          <span><span style="color:#F5A623">●</span> Tráfico alto</span>
          <span><span style="color:#FF4757">●</span> Tráfico crítico</span>
          <span><span style="color:#4D8EF7;opacity:0.5">⬤</span> Zona delimitada</span>
        </div>""", unsafe_allow_html=True)
    else:
        st.info("Datos de coordenadas no disponibles.")

    # Panel de información por zona
    zona_sel = st.selectbox("Seleccionar zona para análisis detallado",
                             list(ZONAS_HUAMANGA.keys()), key="zona_sel")

    lugares_zona = [n for n, d in LUGARES.items()
                    if d["zona"] == zona_sel or zona_sel.lower() in d["zona"].lower()]
    zinfo_sel = ZONAS_HUAMANGA[zona_sel]

    # Vías del dataset cercanas al centro de la zona
    vias_en_zona = []
    for nv in vias_lista:
        coords_nv = via_coords_map.get(nv)
        if coords_nv:
            dist_z = haversine(coords_nv[0], coords_nv[1], zinfo_sel["lat"], zinfo_sel["lon"])
            if dist_z < 900:
                total_z = int(df[df["nombre_via"] == nv]["cantidad"].sum())
                vias_en_zona.append((nv, total_z))
    vias_en_zona.sort(key=lambda x: -x[1])

    top_via_z  = vias_en_zona[0][0] if vias_en_zona else "—"
    top_cant_z = vias_en_zona[0][1] if vias_en_zona else 0
    vias_nombres_z = [v[0] for v in vias_en_zona[:10]]
    traf_ahora_z = int(df[df["nombre_via"].isin(vias_nombres_z) & (df["hora"] == hora_actual)]["cantidad"].mean()) if vias_nombres_z else 0
    niv_z, col_z, _ = nivel_trafico(traf_ahora_z)

    col_p1, col_p2 = st.columns(2)
    with col_p1:
        html_info = f"""
        <div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:14px">
          <span style="color:{col_z}">●</span>  Zona: {zona_sel}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:14px">
          <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Vías detectadas</div>
            <div style="color:#4D8EF7;font-weight:700;font-size:1.2rem;margin-top:3px">{len(vias_en_zona)}</div></div>
          <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Puntos referencia</div>
            <div style="color:#F5A623;font-weight:700;font-size:1.2rem;margin-top:3px">{len(lugares_zona)}</div></div>
          <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Tráfico ahora ({hora_actual:02d}h)</div>
            <div style="color:{col_z};font-weight:700;font-size:1.2rem;margin-top:3px">{traf_ahora_z} veh/h</div></div>
          <div><div style="color:#445577;font-size:0.72rem;text-transform:uppercase">Nivel</div>
            <div style="background:{col_z}22;color:{col_z};padding:3px 10px;border-radius:8px;font-size:0.82rem;font-weight:700;margin-top:3px;display:inline-block">{niv_z}</div></div>
        </div>
        <div style="color:#445577;font-size:0.72rem;text-transform:uppercase;margin-bottom:5px">Vía más transitada</div>
        <div style="color:#EEF2FF;font-weight:600;font-size:0.88rem">{top_via_z[:38]}</div>
        <div style="color:#4D8EF7;font-size:0.78rem;margin-top:3px">{top_cant_z:,} vehículos en total</div>"""
        card(html_info)

    with col_p2:
        _max_z = vias_en_zona[0][1] if vias_en_zona else 1
        html_top5 = f'<div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">🏆 Top 5 vías — {zona_sel}</div>'
        if vias_en_zona:
            for i, (nv, cant) in enumerate(vias_en_zona[:5], 1):
                _niv, _col, _ = nivel_trafico(cant / 1000)
                _pct = int(cant / _max_z * 100)
                html_top5 += f"""
                <div style="margin:9px 0">
                  <div style="display:flex;justify-content:space-between;margin-bottom:4px">
                    <span style="color:#EEF2FF;font-size:0.82rem">{i}. {nv[:34]}</span>
                    <span style="background:{_col}22;color:{_col};padding:1px 7px;border-radius:5px;font-size:0.72rem;font-weight:600">{_niv}</span>
                  </div>
                  <div style="background:#111D35;border-radius:4px;height:6px">
                    <div style="background:{_col};width:{_pct}%;height:100%;border-radius:4px"></div>
                  </div>
                </div>"""
        else:
            html_top5 += '<div style="color:#445577;font-size:0.82rem">Sin vías con coordenadas en esta zona.</div>'
        card(html_top5)

    # Tráfico por día de semana
    por_dia = df.groupby("dia")["cantidad"].mean().reset_index()
    por_dia["dia"] = pd.Categorical(por_dia["dia"], categories=DIAS_ES, ordered=True)
    por_dia = por_dia.sort_values("dia")
    fig_dia = go.Figure(go.Bar(
        x=por_dia["dia"], y=por_dia["cantidad"],
        marker_color=["#FF4757" if d in ["Sábado","Domingo"] else "#4D8EF7" for d in por_dia["dia"]],
    ))
    fig_dia.update_layout(**tema_plotly(), height=220, title="Promedio general por día de semana")
    st.plotly_chart(fig_dia, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 7: COMPARADOR DE RUTAS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "rutas":
    page_header(ICONO_RUTAS, "Comparador de Rutas", "Busca origen y destino — ruta real por calles de Huamanga")

    # ── Session state ──────────────────────────────────────────────────────────
    for _k, _v in [
        ("ruta_orig_txt",""), ("ruta_dest_txt",""),
        ("ruta_orig_coords",None), ("ruta_dest_coords",None),
        ("ruta_orig_nombre",""), ("ruta_dest_nombre",""),
        ("ruta_data",None), ("mapa_centro","medio"),
        ("ruta_historial",[]),
        ("nom_orig_sugs",[]), ("nom_dest_sugs",[]),
    ]:
        if _k not in st.session_state:
            st.session_state[_k] = _v

    # ── Formulario de búsqueda ─────────────────────────────────────────────────
    st.markdown("""
    <div style="background:rgba(17,29,53,0.8);border:1px solid #1A2744;border-radius:14px;padding:18px 20px;margin-bottom:14px">
      <div style="color:#4D8EF7;font-weight:700;font-size:0.85rem;margin-bottom:12px;text-transform:uppercase;letter-spacing:0.8px">
        Busca tu ruta
      </div>""", unsafe_allow_html=True)

    col_o, col_d = st.columns(2)
    with col_o:
        st.markdown('<div style="color:#00C48C;font-size:0.78rem;margin-bottom:4px">ORIGEN</div>', unsafe_allow_html=True)
        txt_orig = st.text_input("Origen (calle, plaza, mercado...)", value=st.session_state.ruta_orig_txt,
                                  placeholder="Ej: Plaza Mayor, Av. Independencia...",
                                  label_visibility="collapsed", key="inp_orig")
        if txt_orig != st.session_state.ruta_orig_txt:
            st.session_state.ruta_orig_txt = txt_orig
            st.session_state.nom_orig_sugs = nominatim_buscar(txt_orig)
            st.session_state.ruta_orig_coords = None
            st.session_state.ruta_orig_nombre = ""

        if st.session_state.nom_orig_sugs and not st.session_state.ruta_orig_coords:
            opciones_o = [f"{s['nombre']} — {s['detalle']}" for s in st.session_state.nom_orig_sugs]
            sel_o = st.selectbox("Selecciona origen", opciones_o, key="sel_orig_nom", label_visibility="collapsed")
            idx_o = opciones_o.index(sel_o)
            sug_o = st.session_state.nom_orig_sugs[idx_o]
            if st.button("Confirmar origen", key="btn_confirm_o"):
                st.session_state.ruta_orig_coords = (sug_o["lat"], sug_o["lon"])
                st.session_state.ruta_orig_nombre = sug_o["nombre"]
                st.session_state.ruta_orig_txt    = sug_o["nombre"]
                st.session_state.nom_orig_sugs    = []
                st.rerun()

        if st.session_state.ruta_orig_coords:
            st.markdown(f'<div style="color:#00C48C;font-size:0.76rem;margin-top:2px">✓ {st.session_state.ruta_orig_nombre}</div>', unsafe_allow_html=True)

    with col_d:
        st.markdown('<div style="color:#FF4757;font-size:0.78rem;margin-bottom:4px">DESTINO</div>', unsafe_allow_html=True)
        txt_dest = st.text_input("Destino (calle, plaza, mercado...)", value=st.session_state.ruta_dest_txt,
                                  placeholder="Ej: Hospital Regional, Terminal...",
                                  label_visibility="collapsed", key="inp_dest")
        if txt_dest != st.session_state.ruta_dest_txt:
            st.session_state.ruta_dest_txt = txt_dest
            st.session_state.nom_dest_sugs = nominatim_buscar(txt_dest)
            st.session_state.ruta_dest_coords = None
            st.session_state.ruta_dest_nombre = ""

        if st.session_state.nom_dest_sugs and not st.session_state.ruta_dest_coords:
            opciones_d = [f"{s['nombre']} — {s['detalle']}" for s in st.session_state.nom_dest_sugs]
            sel_d = st.selectbox("Selecciona destino", opciones_d, key="sel_dest_nom", label_visibility="collapsed")
            idx_d = opciones_d.index(sel_d)
            sug_d = st.session_state.nom_dest_sugs[idx_d]
            if st.button("Confirmar destino", key="btn_confirm_d"):
                st.session_state.ruta_dest_coords = (sug_d["lat"], sug_d["lon"])
                st.session_state.ruta_dest_nombre = sug_d["nombre"]
                st.session_state.ruta_dest_txt    = sug_d["nombre"]
                st.session_state.nom_dest_sugs    = []
                st.rerun()

        if st.session_state.ruta_dest_coords:
            st.markdown(f'<div style="color:#FF4757;font-size:0.76rem;margin-top:2px">✓ {st.session_state.ruta_dest_nombre}</div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # Filtros de horario
    col_r3, col_r4, col_r5 = st.columns(3)
    with col_r3:
        hora_ruta = st.slider("Hora de consulta", 0, 23, hora_actual, key="ruta_hora")
    with col_r4:
        dia_ruta  = st.selectbox("Día de la semana", DIAS_ES, index=now.weekday(), key="ruta_dia")
    with col_r5:
        opciones_fr = ["Día normal"] + list(dict.fromkeys([n for _,(n,f) in sorted(FESTIVIDADES_2026.items()) if f>1.0]))
        fest_ruta = st.selectbox("Condición especial", opciones_fr, key="ruta_fest")

    # Fallback: si el usuario no confirmó con Nominatim, usar LUGARES conocidos
    _orig_ok = st.session_state.ruta_orig_coords is not None
    _dest_ok = st.session_state.ruta_dest_coords is not None

    col_fall1, col_fall2 = st.columns(2)
    if not _orig_ok:
        with col_fall1:
            fallback_o = st.selectbox("O elige origen de la lista", ["—"] + list(LUGARES.keys()), key="fb_orig")
            if fallback_o != "—":
                st.session_state.ruta_orig_coords = (LUGARES[fallback_o]["lat"], LUGARES[fallback_o]["lon"])
                st.session_state.ruta_orig_nombre = fallback_o
                _orig_ok = True
    if not _dest_ok:
        with col_fall2:
            fallback_d = st.selectbox("O elige destino de la lista", ["—"] + list(LUGARES.keys()), key="fb_dest")
            if fallback_d != "—":
                st.session_state.ruta_dest_coords = (LUGARES[fallback_d]["lat"], LUGARES[fallback_d]["lon"])
                st.session_state.ruta_dest_nombre = fallback_d
                _dest_ok = True

    btn_ruta = st.button("CALCULAR RUTA", key="btn_ruta", use_container_width=True,
                          disabled=(not _orig_ok or not _dest_ok))

    # ── Calcular ruta ──────────────────────────────────────────────────────────
    if btn_ruta and _orig_ok and _dest_ok:
        lat_o, lon_o = st.session_state.ruta_orig_coords
        lat_d, lon_d = st.session_state.ruta_dest_coords
        origen_sel   = st.session_state.ruta_orig_nombre
        destino_sel  = st.session_state.ruta_dest_nombre

        if abs(lat_o - lat_d) < 0.0001 and abs(lon_o - lon_d) < 0.0001:
            st.error("El origen y el destino son el mismo punto.")
        else:
            es_fest_r = fest_ruta != "Día normal"
            dia_idx_r = DIAS_SEMANA.get(dia_ruta, 0)

            # Candidatos de vías más cercanas al trayecto
            candidatos = []
            for nv in vias_lista[:80]:
                coords_nv = via_coords_map.get(nv)
                lat_v, lon_v = coords_nv if coords_nv else (-13.1603, -74.2236)
                tv = tipo_via_map.get(nv, "secondary")
                lv = long_via_map.get(nv, 500)
                dist_total = haversine(lat_o, lon_o, lat_v, lon_v) + haversine(lat_v, lon_v, lat_d, lon_d)
                candidatos.append((nv, tv, lv, dist_total, lat_v, lon_v))
            candidatos.sort(key=lambda x: x[3])
            top5 = candidatos[:5]

            resultados_ruta = []
            for nv, tv, lv, dist, lat_v, lon_v in top5:
                res     = predecir_cached(nv, tv, lv, hora_ruta, dia_idx_r, es_fest_r)
                total_r = sum(res.values())
                niv_r, col_r, _ = nivel_trafico(total_r)
                dist_od = haversine(lat_o, lon_o, lat_d, lon_d)
                vel     = {"BAJO":40,"MEDIO":25,"ALTO":15,"CRÍTICO":8}.get(niv_r, 20)
                tiempo  = max(1, int((dist_od / 1000) / vel * 60))
                desglose = " · ".join([f"{t.capitalize()}: {v:.0f}" for t, v in res.items()])
                resultados_ruta.append({
                    "via": nv, "total": total_r, "nivel": niv_r, "color": col_r,
                    "dist": dist, "dist_od": dist_od, "tiempo": tiempo,
                    "res": res, "lat_v": lat_v, "lon_v": lon_v, "desglose": desglose,
                })
            resultados_ruta.sort(key=lambda x: x["total"])

            # Obtener geometría real de OSRM
            osrm_result = osrm_ruta(lon_o, lat_o, lon_d, lat_d)

            st.session_state.ruta_data = {
                "origen_sel": origen_sel, "destino_sel": destino_sel,
                "lat_o": lat_o, "lon_o": lon_o, "lat_d": lat_d, "lon_d": lon_d,
                "hora_ruta": hora_ruta, "dia_ruta": dia_ruta,
                "fest_ruta": fest_ruta, "es_fest_r": es_fest_r,
                "resultados": resultados_ruta, "osrm": osrm_result,
            }
            st.session_state.mapa_centro = "medio"

            # Guardar en historial (últimas 5)
            entrada_hist = {
                "origen": origen_sel[:28], "destino": destino_sel[:28],
                "hora": hora_ruta, "dia": dia_ruta,
                "via": resultados_ruta[0]["via"][:30] if resultados_ruta else "—",
                "nivel": resultados_ruta[0]["nivel"] if resultados_ruta else "—",
            }
            hist = st.session_state.ruta_historial
            hist.insert(0, entrada_hist)
            st.session_state.ruta_historial = hist[:5]

    # ── Mostrar resultados ─────────────────────────────────────────────────────
    if st.session_state.ruta_data is not None:
        rd              = st.session_state.ruta_data
        origen_sel      = rd["origen_sel"];   destino_sel = rd["destino_sel"]
        lat_o           = rd["lat_o"];        lon_o       = rd["lon_o"]
        lat_d           = rd["lat_d"];        lon_d       = rd["lon_d"]
        hora_ruta       = rd["hora_ruta"];    dia_ruta    = rd["dia_ruta"]
        fest_ruta       = rd["fest_ruta"];    es_fest_r   = rd["es_fest_r"]
        resultados_ruta = rd["resultados"]
        osrm_result     = rd.get("osrm")
        recomendada     = resultados_ruta[0]
        alternativas    = resultados_ruta[1:3]
        col_n_r         = recomendada["color"]
        dist_m_od       = recomendada["dist_od"]
        dist_display    = f"{dist_m_od:.0f} m" if dist_m_od < 1000 else f"{dist_m_od/1000:.2f} km"

        # Distancia y duración real de OSRM si está disponible
        if osrm_result:
            dist_osrm = osrm_result["dist"]
            dur_osrm  = osrm_result["dur"]
            dist_display_real = f"{dist_osrm:.0f} m" if dist_osrm < 1000 else f"{dist_osrm/1000:.2f} km"
            dur_min   = max(1, int(dur_osrm / 60))
        else:
            dist_display_real = dist_display
            dur_min = recomendada["tiempo"]

        # Banner RUTA ENCONTRADA
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(0,196,140,0.12),rgba(13,21,38,0.97));
          border:1px solid rgba(0,196,140,0.3);border-radius:16px;padding:16px 24px;margin:14px 0 10px">
          <div style="color:#00C48C;font-weight:700;font-size:0.95rem;margin-bottom:8px">RUTA ENCONTRADA</div>
          <div style="display:flex;gap:18px;flex-wrap:wrap;align-items:center">
            <span style="color:#EEF2FF"><b>DE:</b> {origen_sel}</span>
            <span style="color:#4D8EF7;font-size:1.1rem">→</span>
            <span style="color:#EEF2FF"><b>A:</b> {destino_sel}</span>
          </div>
          <div style="color:#8899BB;font-size:0.82rem;margin-top:6px">
            {dia_ruta} · {hora_ruta:02d}:00h · {'Festividad: ' + fest_ruta if es_fest_r else 'Día normal'}
            {'&nbsp;&nbsp;|&nbsp;&nbsp;Ruta calculada por OSRM (calles reales)' if osrm_result else ''}
          </div>
        </div>""", unsafe_allow_html=True)

        col_info1, col_info2 = st.columns([3, 2])
        with col_info1:
            # Ruta recomendada
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,rgba(13,21,38,0.97),rgba(17,29,53,0.97));
              border:2px solid {col_n_r};border-radius:14px;padding:16px 20px;margin-bottom:10px">
              <div style="font-size:0.7rem;color:#00C48C;text-transform:uppercase;font-weight:700;letter-spacing:1px">OPCIÓN RECOMENDADA</div>
              <div style="font-size:1.05rem;font-weight:700;color:#EEF2FF;margin-top:4px">{recomendada['via'][:42]}</div>
              <div style="display:flex;gap:18px;margin-top:10px;flex-wrap:wrap;align-items:center">
                <div>
                  <span style="font-size:1.5rem;font-weight:800;color:{col_n_r}">{recomendada['total']:.0f}</span>
                  <span style="color:#8899BB;font-size:0.8rem"> veh/h</span>
                  <span style="background:{col_n_r}22;color:{col_n_r};padding:2px 9px;border-radius:7px;font-size:0.75rem;font-weight:600;margin-left:6px">{recomendada['nivel']}</span>
                </div>
              </div>
              <div style="display:flex;gap:18px;margin-top:8px;flex-wrap:wrap">
                <span style="color:#8899BB;font-size:0.8rem">Distancia: {dist_display_real}</span>
                <span style="color:#8899BB;font-size:0.8rem">Tiempo: ~{dur_min} min</span>
              </div>
              <div style="color:#445577;font-size:0.76rem;margin-top:6px">{recomendada['desglose']}</div>
            </div>""", unsafe_allow_html=True)

            for i, alt in enumerate(alternativas, 1):
                col_a    = alt["color"]
                diff_mas = alt["total"] - recomendada["total"]
                st.markdown(f"""
                <div style="background:rgba(13,21,38,0.7);border:1px solid #1A2744;border-radius:11px;
                  padding:12px 18px;margin-bottom:8px">
                  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
                    <div>
                      <div style="font-size:0.68rem;color:#445577;text-transform:uppercase">ALTERNATIVA {i}</div>
                      <div style="color:#EEF2FF;font-weight:500;margin-top:2px">{alt['via'][:40]}</div>
                      <div style="color:#8899BB;font-size:0.75rem;margin-top:2px">+{diff_mas:.0f} veh/h más que la recomendada</div>
                    </div>
                    <div style="text-align:right">
                      <div style="font-size:1.05rem;font-weight:700;color:{col_a}">{alt['total']:.0f} veh/h</div>
                      <span style="background:{col_a}22;color:{col_a};padding:2px 8px;border-radius:6px;font-size:0.72rem">{alt['nivel']}</span>
                    </div>
                  </div>
                </div>""", unsafe_allow_html=True)

            # Consejo en lenguaje natural
            st.markdown(f"""
            <div style="background:rgba(29,106,229,0.07);border:1px solid rgba(77,142,247,0.18);
              border-radius:11px;padding:12px 18px;margin-top:6px;font-size:0.83rem;color:#8899BB;line-height:1.7">
              Para ir de <b style="color:#EEF2FF">{origen_sel}</b> a <b style="color:#EEF2FF">{destino_sel}</b>
              el <b style="color:#EEF2FF">{dia_ruta}</b> a las <b style="color:#EEF2FF">{hora_ruta:02d}:00h</b>,
              la vía más libre es <b style="color:#4D8EF7">{recomendada['via']}</b>
              con <b style="color:{col_n_r}">{recomendada['total']:.0f} veh/h</b> (nivel {recomendada['nivel']}).
              {'Atención: es festividad <b style="color:#F5A623">' + fest_ruta + '</b>, se espera mayor tráfico. ' if es_fest_r else ''}
              Tiempo estimado: <b style="color:#EEF2FF">{dur_min} minutos</b>.
            </div>""", unsafe_allow_html=True)

        with col_info2:
            # Instrucciones paso a paso de OSRM
            if osrm_result and osrm_result.get("pasos"):
                st.markdown("""
                <div style="background:rgba(13,21,38,0.9);border:1px solid #1A2744;border-radius:14px;padding:14px 16px">
                  <div style="color:#4D8EF7;font-size:0.78rem;font-weight:700;text-transform:uppercase;
                    letter-spacing:0.8px;margin-bottom:10px">Instrucciones de navegación</div>""",
                    unsafe_allow_html=True)
                for idx_p, paso in enumerate(osrm_result["pasos"][:8]):
                    dot_color = "#00C48C" if idx_p == 0 else "#FF4757" if idx_p == len(osrm_result["pasos"][:8])-1 else "#4D8EF7"
                    st.markdown(f"""
                    <div style="display:flex;gap:10px;align-items:flex-start;margin-bottom:8px">
                      <div style="min-width:22px;height:22px;border-radius:50%;background:{dot_color}22;
                        border:1.5px solid {dot_color};display:flex;align-items:center;justify-content:center;
                        font-size:0.65rem;color:{dot_color};font-weight:700">{idx_p+1}</div>
                      <div style="color:#CDD8EE;font-size:0.78rem;line-height:1.5">{paso}</div>
                    </div>""", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background:rgba(13,21,38,0.9);border:1px solid #1A2744;border-radius:14px;
                  padding:14px 16px;color:#445577;font-size:0.8rem;text-align:center">
                  Instrucciones de navegación no disponibles<br>
                  <span style="font-size:0.72rem">(OSRM sin conexión — usando geometría local)</span>
                </div>""", unsafe_allow_html=True)

        # ── MAPA DE RUTA ──────────────────────────────────────────────────────
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

        # Panel info + botones de centrado
        gm_url = f"https://www.google.com/maps/dir/{lat_o},{lon_o}/{lat_d},{lon_d}"
        col_panel, col_cb1, col_cb2, col_cb3 = st.columns([3, 1, 1, 1])
        with col_panel:
            st.markdown(f"""
            <div style="background:rgba(17,29,53,0.9);border:1px solid #1A2744;border-radius:10px;
              padding:10px 16px;display:flex;gap:20px;flex-wrap:wrap;align-items:center">
              <span style="color:#445577;font-size:0.72rem;text-transform:uppercase">RUTA:</span>
              <span style="color:#4D8EF7;font-size:0.82rem;font-weight:600">{recomendada['via'][:30]}</span>
              <span style="color:#8899BB;font-size:0.78rem">{dist_display_real}</span>
              <span style="color:#8899BB;font-size:0.78rem">~{dur_min} min</span>
              <span style="background:{col_n_r}22;color:{col_n_r};padding:2px 8px;border-radius:6px;font-size:0.73rem">{recomendada['nivel']}</span>
            </div>""", unsafe_allow_html=True)
        with col_cb1:
            st.markdown(f'<a href="{gm_url}" target="_blank"><button style="width:100%;background:rgba(29,106,229,0.15);'
                        'border:1px solid #1D6AE5;color:#4D8EF7;border-radius:8px;padding:8px 4px;cursor:pointer;'
                        'font-size:0.75rem;font-family:Inter,sans-serif">Google Maps</button></a>',
                        unsafe_allow_html=True)
        with col_cb2:
            if st.button("Origen", key="btn_ctr_orig"):
                st.session_state.mapa_centro = "origen"
        with col_cb3:
            if st.button("Destino", key="btn_ctr_dest"):
                st.session_state.mapa_centro = "destino"

        # Centro del mapa
        dist_m = haversine(lat_o, lon_o, lat_d, lon_d)
        zoom_auto = 15 if dist_m < 500 else 15 if dist_m < 1000 else 14 if dist_m < 2000 else 13
        _mc = st.session_state.get("mapa_centro", "medio")
        if _mc == "origen":
            lat_c, lon_c, zoom_c = lat_o, lon_o, 15
        elif _mc == "destino":
            lat_c, lon_c, zoom_c = lat_d, lon_d, 15
        else:
            lat_c = (lat_o + lat_d) / 2; lon_c = (lon_o + lon_d) / 2; zoom_c = zoom_auto

        # Geometría real de OSRM o fallback local
        if osrm_result and osrm_result.get("coords") and len(osrm_result["coords"]) >= 2:
            path_rec = osrm_result["coords"]
        else:
            path_rec = build_route_path(lon_o, lat_o, lon_d, lat_d, recomendada["via"])

        # Mapa Folium interactivo de ruta
        m_ruta = folium.Map(
            location=[lat_c, lon_c],
            zoom_start=zoom_c,
            tiles="CartoDB positron",
            control_scale=True,
            prefer_canvas=True,
        )

        # Rutas alternativas (debajo de la principal)
        for alt in alternativas:
            diff_v  = alt["total"] - recomendada["total"]
            path_al = build_route_path(lon_o, lat_o, lon_d, lat_d, alt["via"])
            coords_al = [[pt[1], pt[0]] for pt in path_al]
            folium.PolyLine(
                locations=coords_al,
                color="#445577",
                weight=5,
                opacity=0.65,
                tooltip=f"Alternativa: {alt['via']} — {alt['total']:.0f} veh/h (+{diff_v:.0f})",
                popup=folium.Popup(
                    f"<b>Alternativa:</b> {alt['via']}<br>"
                    f"Tráfico: {alt['total']:.0f} veh/h · Nivel: {alt['nivel']}<br>"
                    f"+{diff_v:.0f} veh/h más que la recomendada",
                    max_width=260,
                ),
            ).add_to(m_ruta)

        # Ruta recomendada
        coords_rec = [[pt[1], pt[0]] for pt in path_rec]
        folium.PolyLine(
            locations=coords_rec,
            color="#4D8EF7",
            weight=7,
            opacity=0.92,
            tooltip=f"Ruta recomendada: {recomendada['via']} — {recomendada['total']:.0f} veh/h",
            popup=folium.Popup(
                f"<b>RUTA RECOMENDADA</b><br>{recomendada['via']}<br>"
                f"Tráfico: {recomendada['total']:.0f} veh/h · Nivel: {recomendada['nivel']}<br>"
                f"Distancia: {dist_display_real} · Tiempo: ~{dur_min} min<br>"
                f"{recomendada['desglose']}",
                max_width=280,
            ),
        ).add_to(m_ruta)

        # Marcadores origen y destino
        folium.Marker(
            location=[lat_o, lon_o],
            popup=folium.Popup(f"<b>ORIGEN</b><br>{origen_sel}", max_width=200),
            tooltip=f"ORIGEN: {origen_sel}",
            icon=folium.Icon(color="green", icon="circle", prefix="fa"),
        ).add_to(m_ruta)
        folium.Marker(
            location=[lat_d, lon_d],
            popup=folium.Popup(f"<b>DESTINO</b><br>{destino_sel}", max_width=200),
            tooltip=f"DESTINO: {destino_sel}",
            icon=folium.Icon(color="red", icon="flag", prefix="fa"),
        ).add_to(m_ruta)

        st_folium(m_ruta, use_container_width=True, height=500, key="map_ruta")

        # Leyenda
        st.markdown("""
        <div style="display:flex;gap:20px;margin-top:6px;flex-wrap:wrap;font-size:0.78rem;color:#8899BB">
          <span><span style="color:#00C48C;font-size:1.1rem">●</span> Origen</span>
          <span><span style="color:#FF4757;font-size:1.1rem">●</span> Destino</span>
          <span><span style="color:#4D8EF7">━━</span> Ruta recomendada (OSRM + Map Matching)</span>
          <span><span style="color:#445577">━━</span> Alternativas</span>
          {f'<span style="color:#00C48C;font-size:0.75rem">✓ Map Matching aplicado · Nombres resueltos localmente</span>' if osrm_result and osrm_result.get("map_matched") else ''}
        </div>""", unsafe_allow_html=True)

    # ── Historial de rutas ─────────────────────────────────────────────────────
    if st.session_state.ruta_historial:
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="color:#445577;font-size:0.75rem;font-weight:700;text-transform:uppercase;
          letter-spacing:0.8px;margin-bottom:8px">Historial de búsquedas recientes</div>""",
          unsafe_allow_html=True)
        for h in st.session_state.ruta_historial:
            col_niv = {"BAJO":"#00C48C","MEDIO":"#FFD32A","ALTO":"#F5A623","CRÍTICO":"#FF4757"}.get(h["nivel"],"#445577")
            st.markdown(f"""
            <div style="background:rgba(13,21,38,0.6);border:1px solid #1A2744;border-radius:9px;
              padding:9px 16px;margin-bottom:6px;display:flex;justify-content:space-between;
              align-items:center;flex-wrap:wrap;gap:8px">
              <div style="color:#CDD8EE;font-size:0.8rem">
                {h['origen']} → {h['destino']}
                <span style="color:#445577;font-size:0.72rem;margin-left:8px">{h['dia']} {h['hora']:02d}:00h</span>
              </div>
              <div style="display:flex;gap:8px;align-items:center">
                <span style="color:#4D8EF7;font-size:0.75rem">{h['via']}</span>
                <span style="background:{col_niv}22;color:{col_niv};padding:1px 7px;border-radius:5px;font-size:0.7rem">{h['nivel']}</span>
              </div>
            </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 8: ALERTAS Y RECOMENDACIONES
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "alertas":
    page_header(ICONO_ALERTAS, "Alertas y Recomendaciones", "Avisos inteligentes basados en patrones de tráfico")

    # Alertas activas
    alertas = []
    if 7 <= hora_actual <= 9:
        alertas.append(("🔴 HORA PICO MAÑANA", "Tráfico muy alto. Evita el centro histórico entre 7-9h.", "#FF4757"))
    if 17 <= hora_actual <= 19:
        alertas.append(("🔴 HORA PICO TARDE", "Congestión máxima. Principal afectada: Av. Mariscal Cáceres.", "#FF4757"))
    if hoy in FESTIVIDADES_2026:
        nom, fac = FESTIVIDADES_2026[hoy]
        alertas.append((f"⚠️ HOY: {nom.upper()}", f"Factor de tráfico ×{fac:.1f} — Espera congestión mayor.", "#F5A623"))
    prox_fest = [(d, n, f) for d, (n, f) in sorted(FESTIVIDADES_2026.items()) if 0 <= (d-hoy).days <= 3]
    for d_f, n_f, f_f in prox_fest:
        dias = (d_f - hoy).days
        alertas.append((f"📅 PRÓXIMO: {n_f.upper()}", f"En {dias} día(s). Prepárate para mayor congestión (×{f_f:.1f}).", "#FFD32A"))

    if not alertas:
        alertas.append(("✅ TRÁFICO NORMAL", "No se detectan eventos especiales. Circulación fluida.", "#00C48C"))

    for titulo, msg, col_a in alertas:
        st.markdown(f"""
        <div style="background:rgba(13,21,38,0.95);border-left:4px solid {col_a};
          border-radius:0 12px 12px 0;padding:14px 20px;margin-bottom:10px">
          <div style="color:{col_a};font-weight:700;font-size:0.9rem">{titulo}</div>
          <div style="color:#8899BB;font-size:0.84rem;margin-top:4px">{msg}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Estadísticas de alerta rápida
    hora_pico_alerta = df.groupby("hora")["cantidad"].mean().idxmax()
    via_critica = df.groupby("nombre_via")["cantidad"].sum().idxmax()
    pct_mototaxi = df[df["tipo_vehiculo"]=="mototaxi"]["cantidad"].sum() / df["cantidad"].sum() * 100
    pct_festivo  = df[df["es_festivo"]=="Sí"]["cantidad"].sum() / df["cantidad"].sum() * 100

    col_as1, col_as2, col_as3, col_as4 = st.columns(4)
    with col_as1: kpi_card(ICONO_TIEMPO_REAL, f"{hora_pico_alerta:02d}:00h", "Hora pico crítica", "Mayor congestión", "#FF4757")
    with col_as2: kpi_card(ICONO_VIA, via_critica[:18]+"…" if len(via_critica)>18 else via_critica, "Vía más crítica", None, "#F5A623")
    with col_as3: kpi_card(ICONO_MOTOTAXI, f"{pct_mototaxi:.1f}%", "Tráfico mototaxis", "del total vehicular", "#FF6B6B")
    with col_as4: kpi_card(ICONO_ALERTAS, f"{pct_festivo:.1f}%", "Tráfico en festivos", "sobre total anual", "#C56EFF")

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # Gráfico de congestión por hora
    col_ag1, col_ag2 = st.columns([3, 2])
    with col_ag1:
        por_hora_al = df.groupby("hora")["cantidad"].mean().reset_index()
        colores_al = ["#FF4757" if 7<=h<=9 or 17<=h<=19 else "#FFD32A" if 10<=h<=16 else "#00C48C" for h in por_hora_al["hora"]]
        fig_al = go.Figure(go.Bar(
            x=por_hora_al["hora"], y=por_hora_al["cantidad"],
            marker_color=colores_al,
            hovertemplate="<b>%{x}:00h</b><br>%{y:.1f} veh/reg<extra></extra>",
        ))
        fig_al.add_vrect(x0=6.5, x1=9.5, fillcolor="rgba(255,71,87,0.06)", line_width=0,
                         annotation_text="Pico mañana", annotation_font_color="#FF4757", annotation_position="top left")
        fig_al.add_vrect(x0=16.5, x1=19.5, fillcolor="rgba(255,71,87,0.06)", line_width=0,
                         annotation_text="Pico tarde", annotation_font_color="#FF4757", annotation_position="top right")
        fig_al.update_layout(**tema_plotly(), height=240,
            title="Patrón de congestión por hora — promedio anual",
            xaxis=dict(tickvals=list(range(0,24,2))), yaxis_title="veh/registro")
        st.plotly_chart(fig_al, use_container_width=True)

    with col_ag2:
        # Impacto de festividades
        df_fest_comp = df.groupby("es_festivo")["cantidad"].mean().reset_index()
        fig_fest_al = go.Figure(go.Bar(
            x=["Día normal", "Día festivo"],
            y=[df_fest_comp[df_fest_comp["es_festivo"]=="No"]["cantidad"].values[0] if "No" in df_fest_comp["es_festivo"].values else 0,
               df_fest_comp[df_fest_comp["es_festivo"]=="Sí"]["cantidad"].values[0] if "Sí" in df_fest_comp["es_festivo"].values else 0],
            marker_color=["#4D8EF7","#FF4757"],
            hovertemplate="<b>%{x}</b><br>%{y:.1f} veh/reg<extra></extra>",
        ))
        fig_fest_al.update_layout(**tema_plotly(), height=240, title="Impacto de festividades", yaxis_title="veh/reg promedio")
        st.plotly_chart(fig_fest_al, use_container_width=True)

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    # 4 tarjetas de recomendación profesionales
    st.markdown('<div style="font-size:0.95rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Recomendaciones por perfil de usuario</div>', unsafe_allow_html=True)
    col_rec1, col_rec2, col_rec3, col_rec4 = st.columns(4)

    with col_rec1:
        card(f"""
        <div style="text-align:center;margin-bottom:10px">
          <div style="font-size:1.6rem">🚗</div>
          <div style="color:#4D8EF7;font-weight:700;font-size:0.85rem;margin-top:4px;text-transform:uppercase">Conductores</div>
        </div>
        <div style="color:#8899BB;font-size:0.78rem;line-height:1.9">
          <span style="color:#00C48C">✔</span> Circular antes de las 7:00h<br>
          <span style="color:#00C48C">✔</span> Uso de Av. Independencia fuera de pico<br>
          <span style="color:#FFD32A">⚠</span> Evitar centro 7h–9h y 17h–19h<br>
          <span style="color:#FF4757">✖</span> No estacionar en Av. Mariscal Cáceres<br>
          <span style="color:#FF4757">✖</span> Evitar mercados en horas pico
        </div>""", border_color="#1D6AE5")

    with col_rec2:
        card(f"""
        <div style="text-align:center;margin-bottom:10px">
          <div style="font-size:1.6rem">🚶</div>
          <div style="color:#00C48C;font-weight:700;font-size:0.85rem;margin-top:4px;text-transform:uppercase">Peatones</div>
        </div>
        <div style="color:#8899BB;font-size:0.78rem;line-height:1.9">
          <span style="color:#00C48C">✔</span> Usar pasos peatonales en picos<br>
          <span style="color:#00C48C">✔</span> Mayor visibilidad en horas nocturnas<br>
          <span style="color:#FFD32A">⚠</span> Precaución en Av. Independencia<br>
          <span style="color:#FFD32A">⚠</span> Cuidado en días de mercado (L–V 8h)<br>
          <span style="color:#FF4757">✖</span> No cruzar entre vehículos en festividades
        </div>""", border_color="#00C48C")

    with col_rec3:
        card(f"""
        <div style="text-align:center;margin-bottom:10px">
          <div style="font-size:1.6rem">🛺</div>
          <div style="color:#FF6B6B;font-weight:700;font-size:0.85rem;margin-top:4px;text-transform:uppercase">Mototaxistas</div>
        </div>
        <div style="color:#8899BB;font-size:0.78rem;line-height:1.9">
          <span style="color:#00C48C">✔</span> Mayor demanda: mercados 8h–13h<br>
          <span style="color:#00C48C">✔</span> Pico nocturno festivo: 18h–20h<br>
          <span style="color:#FFD32A">⚠</span> Zonas: Vivanco, 12 de Abril, Plaza Mayor<br>
          <span style="color:#FF4757">✖</span> Evitar Av. Cáceres en hora pico tarde<br>
          <span style="color:#FF4757">✖</span> Sin sobrecargar rutas en Semana Santa
        </div>""", border_color="#FF6B6B")

    with col_rec4:
        card(f"""
        <div style="text-align:center;margin-bottom:10px">
          <div style="font-size:1.6rem">🏛️</div>
          <div style="color:#C56EFF;font-weight:700;font-size:0.85rem;margin-top:4px;text-transform:uppercase">Autoridades</div>
        </div>
        <div style="color:#8899BB;font-size:0.78rem;line-height:1.9">
          <span style="color:#00C48C">✔</span> Refuerzo policial 7h–9h y 17h–19h<br>
          <span style="color:#00C48C">✔</span> Operativos en Semana Santa y Carnaval<br>
          <span style="color:#FFD32A">⚠</span> Plan de desvío para Aniversario Huamanga<br>
          <span style="color:#FFD32A">⚠</span> Señalización dinámica en Av. Independencia<br>
          <span style="color:#FF4757">✖</span> No reducir personal en días ×3.0
        </div>""", border_color="#C56EFF")

# ══════════════════════════════════════════════════════════════════════════════
# PÁGINA 9: PROYECCIONES 2026
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "proyecciones":
    page_header(ICONO_PROYECCIONES, "Proyecciones 2026", "Análisis predictivo del tráfico para todo el año 2026")

    # KPIs proyecciones
    dias_festivos_2026 = len(FESTIVIDADES_2026)
    factor_promedio    = sum(f for _, f in FESTIVIDADES_2026.values()) / dias_festivos_2026
    mes_mas_caotico    = max(range(1,13), key=lambda m: sum(f for d,(n,f) in FESTIVIDADES_2026.items() if d.month==m))
    meses_names_full   = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]
    dias_restantes_26  = (date(2026,12,31) - hoy).days

    cp1, cp2, cp3, cp4 = st.columns(4)
    with cp1: kpi_card(ICONO_CALENDARIO, str(dias_festivos_2026), "Días con evento 2026", None, "#4D8EF7")
    with cp2: kpi_card(ICONO_PROYECCIONES, f"×{factor_promedio:.2f}", "Factor promedio festivo", None, "#F5A623")
    with cp3: kpi_card(ICONO_ALERTAS, meses_names_full[mes_mas_caotico-1], "Mes más crítico", "Mayor acumulado", "#FF4757")
    with cp4: kpi_card(ICONO_TIEMPO_REAL, f"{dias_restantes_26}", "Días restantes 2026", None, "#00C48C")
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Calendario heatmap 2026
    st.markdown('<div style="font-size:1rem;font-weight:600;color:#EEF2FF;margin-bottom:4px">Calendario de intensidad de tráfico 2026</div>', unsafe_allow_html=True)
    st.markdown('<div style="font-size:0.78rem;color:#445577;margin-bottom:12px">Cada celda = 1 día · color por factor de tráfico</div>', unsafe_allow_html=True)

    from datetime import date as _date, timedelta as _td
    _jan1      = _date(2026, 1, 1)
    _start_cal = _jan1 - _td(days=_jan1.weekday())  # lunes 29 dic 2025
    _N_WEEKS   = 54

    _z     = [[None]*_N_WEEKS for _ in range(7)]
    _hover = [[""  ]*_N_WEEKS for _ in range(7)]
    _mes_inicio: dict = {}
    _dias_dow = ["Lun","Mar","Mié","Jue","Vie","Sáb","Dom"]

    for d in pd.date_range("2026-01-01", "2026-12-31"):
        d_date = d.date()
        widx   = (d_date - _start_cal).days // 7
        dow    = d_date.weekday()
        info_f = FESTIVIDADES_2026.get(d_date)
        factor = info_f[1] if info_f else 1.0
        if dow >= 5:
            factor = max(factor, 1.2)
        evento = info_f[0] if info_f else ("Fin de semana" if dow >= 5 else "Día normal")
        _z[dow][widx]     = factor
        _hover[dow][widx] = f"{_dias_dow[dow]} {d_date.strftime('%d %b %Y')}<br>{evento}<br>Factor ×{factor:.1f}"
        if d_date.month not in _mes_inicio:
            _mes_inicio[d_date.month] = widx

    _mes_labels = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]
    _annotations_cal = [
        dict(x=widx, y=-0.9, text=_mes_labels[m-1], showarrow=False,
             font=dict(color="#8899BB", size=10), xref="x", yref="y", xanchor="left")
        for m, widx in sorted(_mes_inicio.items())
    ]

    fig_cal = go.Figure(go.Heatmap(
        z=_z,
        colorscale=[
            [0.00, "#0D1526"],
            [0.01, "#00C48C"],
            [0.35, "#FFD32A"],
            [0.65, "#F5A623"],
            [1.00, "#FF4757"],
        ],
        zmin=1.0, zmax=3.0,
        showscale=True,
        xgap=3, ygap=3,
        hovertemplate="%{text}<extra></extra>",
        text=_hover,
        colorbar=dict(
            title=dict(text="Factor", font=dict(color="#8899BB", size=11)),
            tickfont=dict(color="#8899BB", size=10),
            tickvals=[1.0, 1.5, 2.0, 2.5, 3.0],
            ticktext=["×1.0", "×1.5", "×2.0", "×2.5", "×3.0"],
            len=0.85, thickness=14,
            bgcolor="rgba(0,0,0,0)",
            bordercolor="rgba(0,0,0,0)",
        ),
    ))
    fig_cal.update_layout(
        **tema_plotly(), height=240,
        annotations=_annotations_cal,
        xaxis=dict(showticklabels=False, showgrid=False, zeroline=False,
                   range=[-0.5, _N_WEEKS - 0.5]),
        yaxis=dict(
            tickvals=list(range(7)),
            ticktext=["L","M","X","J","V","S","D"],
            showgrid=False,
            autorange="reversed",
            tickfont=dict(size=10, color="#8899BB"),
        ),
        margin=dict(l=30, r=80, t=10, b=45),
    )
    st.plotly_chart(fig_cal, use_container_width=True)

    # Leyenda de colores
    st.markdown(
        '<div style="display:flex;gap:20px;align-items:center;margin-top:-8px;margin-bottom:16px;flex-wrap:wrap">'
        '<span style="font-size:0.72rem;color:#445577">Intensidad:</span>'
        '<span style="display:flex;align-items:center;gap:5px;font-size:0.72rem;color:#8899BB"><span style="width:12px;height:12px;background:#00C48C;border-radius:2px;display:inline-block"></span>Normal</span>'
        '<span style="display:flex;align-items:center;gap:5px;font-size:0.72rem;color:#8899BB"><span style="width:12px;height:12px;background:#FFD32A;border-radius:2px;display:inline-block"></span>Moderado</span>'
        '<span style="display:flex;align-items:center;gap:5px;font-size:0.72rem;color:#8899BB"><span style="width:12px;height:12px;background:#F5A623;border-radius:2px;display:inline-block"></span>Alto</span>'
        '<span style="display:flex;align-items:center;gap:5px;font-size:0.72rem;color:#8899BB"><span style="width:12px;height:12px;background:#FF4757;border-radius:2px;display:inline-block"></span>Crítico</span>'
        '</div>',
        unsafe_allow_html=True
    )

    # ── Intensidad mensual 2026 ────────────────────────────────────────────────
    meses_intensidad = []
    for m in range(1, 13):
        dias_m  = [d for d in FESTIVIDADES_2026 if d.month == m]
        factor_m = sum(FESTIVIDADES_2026[d][1] for d in dias_m) / max(1, len(dias_m)) if dias_m else 1.0
        n_fest_m = len(dias_m)
        meses_intensidad.append({"mes": meses_names_full[m-1], "factor": factor_m, "n_fest": n_fest_m})
    df_meses_i = pd.DataFrame(meses_intensidad)
    colores_meses_i = ["#FF4757" if f>=2.2 else "#F5A623" if f>=1.6 else "#FFD32A" if f>=1.2 else "#4D8EF7" for f in df_meses_i["factor"]]

    fig_meses_i = go.Figure()
    fig_meses_i.add_trace(go.Bar(
        x=df_meses_i["mes"], y=df_meses_i["factor"],
        marker_color=colores_meses_i,
        text=[f"×{f:.1f}" for f in df_meses_i["factor"]],
        textposition="outside", textfont=dict(color="#8899BB", size=10),
        hovertemplate="<b>%{x}</b><br>Factor promedio: ×%{y:.2f}<extra></extra>",
    ))
    fig_meses_i.add_trace(go.Scatter(
        x=df_meses_i["mes"], y=df_meses_i["n_fest"],
        mode="lines+markers", name="N° días festivos",
        yaxis="y2", line=dict(color="#C56EFF", width=2, dash="dot"),
        marker=dict(size=5, color="#C56EFF"),
        hovertemplate="<b>%{x}</b><br>%{y} días festivos<extra></extra>",
    ))
    fig_meses_i.update_layout(
        **tema_plotly(), height=260,
        title="Intensidad promedio por mes 2026",
        yaxis_title="Factor promedio",
        yaxis2=dict(title="Días festivos", overlaying="y", side="right",
                    gridcolor="rgba(0,0,0,0)", color="#C56EFF"),
        legend=dict(orientation="h", y=1.08, font=dict(size=10)),
        margin=dict(l=10, r=60, t=40, b=10),
    )
    st.plotly_chart(fig_meses_i, use_container_width=True)

    # Top 10 días más caóticos + simulador por mes
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.markdown('<div style="font-size:0.9rem;font-weight:600;color:#EEF2FF;margin-bottom:10px">Top 10 días más caóticos de 2026</div>', unsafe_allow_html=True)
        top10_dias = sorted(FESTIVIDADES_2026.items(), key=lambda x: -x[1][1])[:10]
        html_top = ""
        for i, (d_t, (nombre_t, factor_t)) in enumerate(top10_dias, 1):
            col_f2 = "#FF4757" if factor_t >= 2.5 else "#F5A623" if factor_t >= 1.8 else "#FFD32A"
            dias_t = (d_t - hoy).days
            estado_t = "Pasó" if dias_t < 0 else "Hoy" if dias_t == 0 else f"En {dias_t}d"
            html_top += f"""
            <div style="display:flex;justify-content:space-between;align-items:center;
              padding:9px 0;border-bottom:1px solid #0D1526">
              <div>
                <span style="color:#445577;font-size:0.75rem">{i}. </span>
                <span style="color:#EEF2FF;font-size:0.82rem">{d_t.strftime('%d %b')} — {nombre_t[:28]}</span>
                <span style="color:#445577;font-size:0.72rem;margin-left:6px">{estado_t}</span>
              </div>
              <span style="background:{col_f2}22;color:{col_f2};padding:2px 8px;border-radius:6px;font-size:0.75rem;font-weight:600">×{factor_t:.1f}</span>
            </div>"""
        card(html_top)

    with col_p2:
        mes_sel = st.selectbox("Explorar intensidad mensual", meses_names_full, key="mes_proy")
        mes_n   = meses_names_full.index(mes_sel) + 1
        dias_mes = pd.date_range(f"2026-{mes_n:02d}-01", periods=31, freq="D")
        dias_mes = [d for d in dias_mes if d.month == mes_n]
        factores_mes, colores_mes, nombres_mes = [], [], []
        for d in dias_mes:
            info_f = FESTIVIDADES_2026.get(d.date())
            f = info_f[1] if info_f else (1.2 if d.weekday() >= 5 else 1.0)
            factores_mes.append(f)
            colores_mes.append("#FF4757" if f>=2.5 else "#F5A623" if f>=1.8 else "#FFD32A" if f>=1.4 else "#4D8EF7")
            nombres_mes.append(info_f[0] if info_f else ("Fin de semana" if d.weekday()>=5 else ""))

        fig_mes2 = go.Figure(go.Bar(
            x=[d.strftime("%d") for d in dias_mes],
            y=factores_mes, marker_color=colores_mes,
            text=nombres_mes,
            hovertemplate="Día <b>%{x}</b><br>Factor: ×%{y:.1f}<br>%{text}<extra></extra>",
        ))
        fig_mes2.add_hline(y=1.0, line_dash="dot", line_color="#445577",
                           annotation_text="Día normal", annotation_font_color="#445577")
        fig_mes2.update_layout(**tema_plotly(), height=260,
            title=f"Intensidad diaria — {mes_sel} 2026", yaxis_title="Factor ×")
        st.plotly_chart(fig_mes2, use_container_width=True)

    # ── Simulador de fecha específica ─────────────────────────────────────────
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    st.markdown('<div style="font-size:1rem;font-weight:600;color:#EEF2FF;margin-bottom:12px">Simulador de predicción para fecha específica</div>', unsafe_allow_html=True)

    col_sim1, col_sim2 = st.columns([1, 2])
    with col_sim1:
        fecha_sim = st.date_input("Selecciona una fecha en 2026",
                                   value=date(2026, 4, 25),
                                   min_value=date(2026,1,1),
                                   max_value=date(2026,12,31), key="fecha_sim")
    with col_sim2:
        info_fecha = FESTIVIDADES_2026.get(fecha_sim)
        dow_sim  = fecha_sim.weekday()
        dow_name = DIAS_ES[dow_sim]
        es_fest_s = info_fecha is not None
        factor_s  = info_fecha[1] if info_fecha else (1.2 if dow_sim >= 5 else 1.0)
        col_fs = "#FF4757" if factor_s >= 2.5 else "#F5A623" if factor_s >= 1.8 else "#FFD32A" if factor_s >= 1.4 else "#00C48C"
        tipo_dia = info_fecha[0] if info_fecha else ("Fin de semana" if dow_sim >= 5 else "Día normal")
        st.markdown(
            f'<div style="background:{col_fs}11;border:1px solid {col_fs}44;border-radius:12px;padding:14px 18px;margin-top:4px">'
            f'<div style="color:{col_fs};font-weight:700;font-size:0.9rem">{tipo_dia}</div>'
            f'<div style="color:#EEF2FF;font-size:0.85rem;margin-top:4px">{dow_name} {fecha_sim.strftime("%d/%m/%Y")}</div>'
            f'<div style="color:#8899BB;font-size:0.78rem;margin-top:3px">Factor de tráfico estimado: <b style="color:{col_fs}">×{factor_s:.1f}</b></div>'
            f'</div>',
            unsafe_allow_html=True
        )

    # Simulación automática — sin necesidad de botón
    dia_idx_s      = fecha_sim.weekday()
    horas_sim      = list(range(24))
    top5_vias_sim  = df.groupby("nombre_via")["cantidad"].sum().nlargest(5).index.tolist()

    # KPIs de la simulación
    _total_dia_sim = 0
    _hora_pico_s   = 0
    _pico_val_s    = 0
    _vals_total_s  = []
    _tv_s0  = tipo_via_map.get(top5_vias_sim[0], "secondary")
    _lv_s0  = long_via_map.get(top5_vias_sim[0], 500)
    for h_s in horas_sim:
        v_h = sum(predecir_cached(top5_vias_sim[0], _tv_s0, _lv_s0, h_s, dia_idx_s, es_fest_s).values())
        _vals_total_s.append(v_h)
        if v_h > _pico_val_s:
            _pico_val_s = v_h
            _hora_pico_s = h_s
    _total_dia_sim = sum(_vals_total_s)

    # Calcular estadísticas comparativas vs día normal de referencia
    _dia_normal_idx = 0  # Lunes sin festivo como referencia
    _vals_normal_s  = [sum(predecir_cached(top5_vias_sim[0], _tv_s0, _lv_s0, h_s, _dia_normal_idx, False).values()) for h_s in horas_sim]
    _total_normal_s = sum(_vals_normal_s) or 1
    _pct_vs_normal  = (_total_dia_sim - _total_normal_s) / _total_normal_s * 100
    _signo_pct      = "+" if _pct_vs_normal >= 0 else ""
    _col_pct        = "#FF4757" if _pct_vs_normal > 20 else "#F5A623" if _pct_vs_normal > 5 else "#00C48C"

    # Mejores y peores horas
    _sorted_horas = sorted(range(24), key=lambda h: _vals_total_s[h])
    _horas_tranquilas = _sorted_horas[:3]
    _horas_congestion = sorted(_sorted_horas[-3:], reverse=True)

    # Nivel general del día
    _niv_s, _col_niv_s, _em_niv_s = nivel_trafico(_pico_val_s)

    ks1, ks2, ks3, ks4 = st.columns(4)
    with ks1: kpi_card("📅", fecha_sim.strftime("%d %b"), "Fecha simulada", dow_name, col_fs)
    with ks2: kpi_card("🚦", f"{_pico_val_s:.0f}", "Pico estimado veh/h", f"{_hora_pico_s:02d}:00h", "#FF4757")
    with ks3: kpi_card("📊", f"{_signo_pct}{_pct_vs_normal:.0f}%", "vs día normal", "respecto al lunes base", _col_pct)
    with ks4: kpi_card("×", f"{factor_s:.1f}", "Factor del día", _niv_s, col_fs)

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    # Panel de estadísticas del día
    _h_tranq_txt = " · ".join([f"{h:02d}:00h" for h in _horas_tranquilas])
    _h_cong_txt  = " · ".join([f"{h:02d}:00h" for h in _horas_congestion])
    _recom = ("Día crítico — evita circular en horas pico y el centro histórico." if factor_s >= 2.5
              else "Tráfico elevado — sal más temprano o después de las 20:00h." if factor_s >= 1.8
              else "Tráfico moderado — planifica evitando las horas pico." if factor_s >= 1.4
              else "Tráfico normal — condiciones habituales de circulación.")

    st.markdown(
        f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:14px">'
        f'<div style="background:#0D1526;border:1px solid #1A2744;border-radius:12px;padding:14px 16px">'
        f'<div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">Horas más tranquilas</div>'
        f'<div style="color:#00C48C;font-weight:600;font-size:0.85rem">{_h_tranq_txt}</div>'
        f'<div style="color:#445577;font-size:0.72rem;margin-top:4px">Menor flujo vehicular</div>'
        f'</div>'
        f'<div style="background:#0D1526;border:1px solid #1A2744;border-radius:12px;padding:14px 16px">'
        f'<div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">Horas de mayor congestión</div>'
        f'<div style="color:#FF4757;font-weight:600;font-size:0.85rem">{_h_cong_txt}</div>'
        f'<div style="color:#445577;font-size:0.72rem;margin-top:4px">Evitar si es posible</div>'
        f'</div>'
        f'<div style="background:#0D1526;border:1px solid {col_fs}33;border-radius:12px;padding:14px 16px">'
        f'<div style="color:#445577;font-size:0.7rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">Recomendación</div>'
        f'<div style="color:{col_fs};font-weight:600;font-size:0.82rem;line-height:1.4">{_recom}</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # Gráfico 24h — top 5 vías más transitadas
    colores_lineas = ["#4D8EF7","#FF6B6B","#00C48C","#F5A623","#C56EFF"]
    fig_sim = go.Figure()
    for k_s, nv_s in enumerate(top5_vias_sim):
        tv_s = tipo_via_map.get(nv_s, "secondary")
        lv_s = long_via_map.get(nv_s, 500)
        vals_s = [sum(predecir_cached(nv_s, tv_s, lv_s, h_s, dia_idx_s, es_fest_s).values()) for h_s in horas_sim]
        fig_sim.add_trace(go.Scatter(
            x=horas_sim, y=vals_s, mode="lines", name=nv_s[:30],
            line=dict(width=2, shape="spline", color=colores_lineas[k_s]),
            fill="tozeroy" if k_s == 0 else "none",
            fillcolor="rgba({},{},{},0.09)".format(*[int(colores_lineas[k_s][i:i+2],16) for i in (1,3,5)]),
            hovertemplate=f"<b>{nv_s[:30]}</b><br>%{{x}}:00h → %{{y:.0f}} veh/h<extra></extra>",
        ))

    fig_sim.add_vrect(x0=6.5, x1=9.5, fillcolor="rgba(255,71,87,0.07)", line_width=0,
                      annotation_text="Pico mañana", annotation_font_color="#FF4757",
                      annotation_position="top left")
    fig_sim.add_vrect(x0=16.5, x1=19.5, fillcolor="rgba(255,71,87,0.07)", line_width=0,
                      annotation_text="Pico tarde", annotation_font_color="#FF4757",
                      annotation_position="top right")
    fig_sim.update_layout(
        **tema_plotly(), height=300,
        title=f"Predicción 24h para {dow_name} {fecha_sim.strftime('%d/%m/%Y')} — Top 5 vías más transitadas",
        xaxis=dict(tickvals=list(range(0,24,2)), title="Hora del día"),
        yaxis_title="vehículos / hora",
        legend=dict(font=dict(color="#8899BB", size=10), orientation="h", y=1.12),
    )
    st.plotly_chart(fig_sim, use_container_width=True)

    # Desglose por tipo de vehículo para la vía más transitada a la hora pico
    st.markdown(f'<div style="font-size:0.85rem;font-weight:600;color:#EEF2FF;margin-bottom:8px">Desglose vehicular en hora pico ({_hora_pico_s:02d}:00h) — {top5_vias_sim[0][:40]}</div>', unsafe_allow_html=True)
    res_pico = predecir_cached(top5_vias_sim[0], _tv_s0, _lv_s0, _hora_pico_s, dia_idx_s, es_fest_s)
    total_pico = sum(res_pico.values()) or 1
    cols_veh = st.columns(len(TIPOS_VEHICULO))
    for i_v, tv_v in enumerate(TIPOS_VEHICULO):
        val_v = res_pico.get(tv_v, 0)
        pct_v = val_v / total_pico * 100
        col_v = COLOR_VEH.get(tv_v, "#4D8EF7")
        with cols_veh[i_v]:
            st.markdown(
                f'<div style="background:#0D1526;border:1px solid {col_v}33;border-radius:10px;padding:10px 8px;text-align:center">'
                f'<div style="color:{col_v};font-weight:700;font-size:1rem">{val_v:.0f}</div>'
                f'<div style="color:#8899BB;font-size:0.68rem;margin-top:2px">{tv_v}</div>'
                f'<div style="color:{col_v};font-size:0.72rem;font-weight:600">{pct_v:.0f}%</div>'
                f'</div>',
                unsafe_allow_html=True
            )

# ── Footer global ──────────────────────────────────────────────────────────────
_n_registros = f"{len(df):,}"
_n_vias = df['nombre_via'].nunique()
st.markdown(f"""
<div style="margin-top:40px;padding:16px 0;border-top:1px solid #1A2744;
  display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
  <div style="color:#445577;font-size:0.72rem">
    Sistema Predictivo de Tráfico Vehicular · Huamanga, Ayacucho · Perú 2026
  </div>
  <div style="display:flex;gap:16px;flex-wrap:wrap">
    <span style="color:#8899BB;font-size:0.7rem">{_n_registros} registros</span>
    <span style="color:#8899BB;font-size:0.7rem">{_n_vias} vías reales OSM</span>
    <span style="color:#4D8EF7;font-size:0.7rem;font-weight:600">Random Forest · R²=0.886</span>
    <span style="color:#8899BB;font-size:0.7rem">Nominatim + OSRM</span>
  </div>
</div>""", unsafe_allow_html=True)
