"""
Iconos SVG profesionales para la app de tráfico de Huamanga.

¿Qué hace este módulo?
  Define todos los iconos de la aplicación como cadenas SVG inline.
  Al ser SVG (vectoriales), los iconos son nítidos en cualquier tamaño y
  se pueden personalizar el color desde CSS sin necesidad de archivos externos.

Grupos de iconos:
  ICONO_DASHBOARD / VIA / PREDICTOR / CALENDARIO → íconos del menú lateral
  ICONO_SEMAFORO_* → indicadores de nivel de tráfico (verde/amarillo/naranja/rojo)
  ICONO_FLECHA_*   → tendencias de tráfico (subiendo/bajando)
  ICONO_PIN_*      → marcadores del mapa (origen verde, destino rojo)
  ICONOS_VEH       → diccionario con icono SVG para cada tipo de vehículo
  MEDALLA          → medallas 1°/2°/3° para el ranking de vías
  icono_nivel()    → función que retorna el icono de semáforo según el nivel de tráfico
"""

ICONO_DASHBOARD = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="1" y="1" width="7" height="7" rx="1.5" fill="#4D8EF7"/><rect x="12" y="1" width="7" height="7" rx="1.5" fill="#4D8EF7" opacity="0.6"/><rect x="1" y="12" width="7" height="7" rx="1.5" fill="#4D8EF7" opacity="0.6"/><rect x="12" y="12" width="7" height="7" rx="1.5" fill="#4D8EF7" opacity="0.4"/></svg>'

ICONO_VIA = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M3 17L10 3L17 17" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round"/><path d="M6 12H14" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round"/></svg>'

ICONO_PREDICTOR = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="8" stroke="#4D8EF7" stroke-width="2"/><circle cx="10" cy="10" r="3" fill="#4D8EF7"/><path d="M10 2V5M10 15V18M2 10H5M15 10H18" stroke="#4D8EF7" stroke-width="1.5" stroke-linecap="round"/></svg>'

ICONO_CALENDARIO = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="2" y="4" width="16" height="14" rx="2" stroke="#4D8EF7" stroke-width="2"/><path d="M2 8H18" stroke="#4D8EF7" stroke-width="2"/><path d="M6 2V5M14 2V5" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round"/><rect x="5" y="11" width="3" height="3" rx="0.5" fill="#4D8EF7" opacity="0.6"/><rect x="11" y="11" width="3" height="3" rx="0.5" fill="#4D8EF7" opacity="0.6"/></svg>'

ICONO_TIEMPO_REAL = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="8" stroke="#4D8EF7" stroke-width="2"/><path d="M10 6V10L13 12" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round"/><circle cx="10" cy="10" r="1.5" fill="#4D8EF7"/></svg>'

ICONO_ZONAS = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M2 2H9V9H2V2Z" fill="#4D8EF7" opacity="0.8"/><path d="M11 2H18V9H11V2Z" fill="#4D8EF7" opacity="0.5"/><path d="M2 11H9V18H2V11Z" fill="#4D8EF7" opacity="0.5"/><path d="M11 11H18V18H11V11Z" fill="#4D8EF7" opacity="0.3"/></svg>'

ICONO_RUTAS = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="4" cy="4" r="2.5" fill="#00C48C"/><circle cx="16" cy="16" r="2.5" fill="#FF4757"/><path d="M4 6.5C4 6.5 4 12 10 12C16 12 16 13.5 16 13.5" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round"/></svg>'

ICONO_ALERTAS = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M10 2L18 17H2L10 2Z" stroke="#F5A623" stroke-width="2" stroke-linejoin="round"/><path d="M10 9V12" stroke="#F5A623" stroke-width="2" stroke-linecap="round"/><circle cx="10" cy="14.5" r="1" fill="#F5A623"/></svg>'

ICONO_PROYECCIONES = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M2 16L7 9L11 13L15 7L18 10" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M15 7H18V10" stroke="#4D8EF7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

ICONO_SEMAFORO_VERDE = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="7" cy="7" r="6" fill="#00C48C" opacity="0.25" stroke="#00C48C" stroke-width="1.5"/><circle cx="7" cy="7" r="3.5" fill="#00C48C"/></svg>'

ICONO_SEMAFORO_AMARILLO = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="7" cy="7" r="6" fill="#FFD32A" opacity="0.25" stroke="#FFD32A" stroke-width="1.5"/><circle cx="7" cy="7" r="3.5" fill="#FFD32A"/></svg>'

ICONO_SEMAFORO_NARANJA = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="7" cy="7" r="6" fill="#F5A623" opacity="0.25" stroke="#F5A623" stroke-width="1.5"/><circle cx="7" cy="7" r="3.5" fill="#F5A623"/></svg>'

ICONO_SEMAFORO_ROJO = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="7" cy="7" r="6" fill="#FF4757" opacity="0.25" stroke="#FF4757" stroke-width="1.5"/><circle cx="7" cy="7" r="3.5" fill="#FF4757"/></svg>'

ICONO_FLECHA_ARRIBA = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M7 11V3M7 3L4 6M7 3L10 6" stroke="#00C48C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

ICONO_FLECHA_ABAJO = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M7 3V11M7 11L4 8M7 11L10 8" stroke="#FF4757" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

ICONO_BUSCAR = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="8" cy="8" r="5.5" stroke="#8899BB" stroke-width="1.8"/><path d="M12.5 12.5L16 16" stroke="#8899BB" stroke-width="1.8" stroke-linecap="round"/></svg>'

ICONO_PIN_VERDE = '<svg width="22" height="22" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M11 2C7.69 2 5 4.69 5 8C5 12.5 11 20 11 20C11 20 17 12.5 17 8C17 4.69 14.31 2 11 2Z" fill="#00C48C"/><circle cx="11" cy="8" r="2.5" fill="white"/></svg>'

ICONO_PIN_ROJO = '<svg width="22" height="22" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M11 2C7.69 2 5 4.69 5 8C5 12.5 11 20 11 20C11 20 17 12.5 17 8C17 4.69 14.31 2 11 2Z" fill="#FF4757"/><circle cx="11" cy="8" r="2.5" fill="white"/></svg>'

ICONO_RUTA_OK = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M3 9L7 13L15 5" stroke="#00C48C" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

ICONO_MOTOTAXI = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="5" cy="14" r="2.5" stroke="#FF6B6B" stroke-width="1.5"/><circle cx="15" cy="14" r="2.5" stroke="#FF6B6B" stroke-width="1.5"/><path d="M7.5 14V11L10 8H13L15 11V14" stroke="#FF6B6B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><rect x="9" y="5" width="4" height="3" rx="1" stroke="#FF6B6B" stroke-width="1.5"/></svg>'

ICONO_AUTO = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="5.5" cy="14.5" r="2" stroke="#4D8EF7" stroke-width="1.5"/><circle cx="14.5" cy="14.5" r="2" stroke="#4D8EF7" stroke-width="1.5"/><path d="M3.5 14.5V11L6 7H14L16.5 11V14.5" stroke="#4D8EF7" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 7L7 10H13L14 7" stroke="#4D8EF7" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'

ICONO_BUS = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="2" y="4" width="16" height="11" rx="2" stroke="#00C48C" stroke-width="1.5"/><circle cx="5.5" cy="15.5" r="1.5" stroke="#00C48C" stroke-width="1.5"/><circle cx="14.5" cy="15.5" r="1.5" stroke="#00C48C" stroke-width="1.5"/><path d="M2 9H18" stroke="#00C48C" stroke-width="1.5"/><path d="M7 4V9M13 4V9" stroke="#00C48C" stroke-width="1.5" stroke-linecap="round"/></svg>'

# Diccionario: tipo de vehículo → icono SVG correspondiente
# Usado en la app para mostrar el ícono junto a cada tipo en las predicciones
ICONOS_VEH = {
    "auto":      ICONO_AUTO,
    "mototaxi":  ICONO_MOTOTAXI,
    "moto":      '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="4.5" cy="14" r="2.5" stroke="#F5A623" stroke-width="1.5"/><circle cx="15.5" cy="14" r="2.5" stroke="#F5A623" stroke-width="1.5"/><path d="M7 14V11L10 8L14 10V14" stroke="#F5A623" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "combi":     '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="1" y="5" width="15" height="10" rx="2" stroke="#C56EFF" stroke-width="1.5"/><circle cx="4.5" cy="15.5" r="1.5" stroke="#C56EFF" stroke-width="1.5"/><circle cx="12.5" cy="15.5" r="1.5" stroke="#C56EFF" stroke-width="1.5"/><rect x="16" y="7" width="3" height="6" rx="1" stroke="#C56EFF" stroke-width="1.5"/><path d="M1 9H16" stroke="#C56EFF" stroke-width="1.5"/></svg>',
    "bus":       ICONO_BUS,
    "camion":    '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="1" y="6" width="12" height="9" rx="1.5" stroke="#FFD32A" stroke-width="1.5"/><path d="M13 8H17L19 11V15H13V8Z" stroke="#FFD32A" stroke-width="1.5" stroke-linejoin="round"/><circle cx="4.5" cy="15.5" r="1.5" stroke="#FFD32A" stroke-width="1.5"/><circle cx="15.5" cy="15.5" r="1.5" stroke="#FFD32A" stroke-width="1.5"/></svg>',
    "bicicleta": '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="4.5" cy="13.5" r="3" stroke="#67E8F9" stroke-width="1.5"/><circle cx="15.5" cy="13.5" r="3" stroke="#67E8F9" stroke-width="1.5"/><path d="M4.5 13.5L8 8H12L15.5 13.5" stroke="#67E8F9" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="10" cy="6" r="1.5" stroke="#67E8F9" stroke-width="1.5"/></svg>',
}

ICONO_RANKING = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="6" y="4" width="6" height="12" rx="1" fill="#F5A623"/><rect x="1" y="7" width="5" height="9" rx="1" fill="#4D8EF7" opacity="0.7"/><rect x="12" y="9" width="5" height="7" rx="1" fill="#4D8EF7" opacity="0.5"/><path d="M9 1L9.8 3H12L10.1 4.5L10.8 7L9 5.8L7.2 7L7.9 4.5L6 3H8.2L9 1Z" fill="#FFD32A"/></svg>'

ICONO_VEHICULO = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="4.5" cy="13" r="2" stroke="#4D8EF7" stroke-width="1.5"/><circle cx="13.5" cy="13" r="2" stroke="#4D8EF7" stroke-width="1.5"/><path d="M2.5 13V10L5 6H13L15.5 10V13" stroke="#4D8EF7" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 6L5.8 9.5H12.2L13 6" stroke="#4D8EF7" stroke-width="1.3" stroke-linecap="round"/></svg>'

ICONO_FESTIVIDAD = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M9 2L10.2 6H14.5L11 8.6L12.3 13L9 10.5L5.7 13L7 8.6L3.5 6H7.8L9 2Z" fill="#C56EFF" opacity="0.85"/><circle cx="3" cy="3" r="1.2" fill="#FFD32A"/><circle cx="15" cy="5" r="1" fill="#00C48C"/><circle cx="14" cy="15" r="1.2" fill="#FF4757"/><circle cx="4" cy="14" r="0.9" fill="#F5A623"/></svg>'

# Medallas HTML para el ranking de vías más transitadas (1°=dorado, 2°=plata, 3°=bronce)
MEDALLA = {
    1: '<span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;background:#B8860B;color:#FFD700;font-size:0.72rem;font-weight:800;margin-right:6px;flex-shrink:0">1</span>',
    2: '<span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;background:#4A5568;color:#C0C0C0;font-size:0.72rem;font-weight:800;margin-right:6px;flex-shrink:0">2</span>',
    3: '<span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;background:#6B3A2A;color:#CD7F32;font-size:0.72rem;font-weight:800;margin-right:6px;flex-shrink:0">3</span>',
}

def icono_nivel(nivel: str) -> str:
    """Retorna el icono de semáforo SVG que corresponde al nivel de tráfico dado."""
    m = {"BAJO": ICONO_SEMAFORO_VERDE, "MEDIO": ICONO_SEMAFORO_AMARILLO,
         "ALTO": ICONO_SEMAFORO_NARANJA, "CRÍTICO": ICONO_SEMAFORO_ROJO}
    return m.get(nivel, ICONO_SEMAFORO_VERDE)
