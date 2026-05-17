"""
FASE 1 — Generación de datos sintéticos de tráfico vehicular
Proyecto: Predicción de Tráfico Vehicular — Huamanga, Ayacucho
Versión 4 — Cubre 2024 + 2025 + 2026 (hasta fecha actual).

¿Qué hace este script?
  Genera el dataset principal de tráfico (trafico_vehicular_huamanga.csv)
  combinando la red vial real de OpenStreetMap con patrones horarios peruanos
  y el calendario festivo oficial de Ayacucho. Produce ~700,000 registros
  sintéticos pero realistas que el modelo de Machine Learning usará para aprender.

Fuentes consultadas:
- Calendario festivo Ayacucho: serperuano.com, iperu.org, urgenteayacucho.com
- Patrones horarios Perú: Municipalidad de Lima, AAP, Infobae Perú
- Carnavales 2024 (10-14 feb, 40mil visitantes): larepublica.pe
- Carnavales 2025 (1-5 mar): cronograma oficial Municipalidad Huamanga
- Carnavales 2026 (3-18 feb): cronograma oficial / infobea.com
- Señor de Quinuapata (12-17 sep): evento más importante de Huamanga
- Batalla de Ayacucho (9 dic): efeméride histórica nacional
- Semana Santa 2024: Pascua 31 mar; 2025: Pascua 20 abr; 2026: Pascua 5 abr
- Rutas urbanas Huamanga: ~30 rutas (PMUS), Corredor Troncal MTC oct-2024
"""

import sys, csv, os, random, re
from datetime import date, timedelta

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# Semilla fija para reproducibilidad: los mismos datos se generan siempre
SEED = 42
random.seed(SEED)

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
RED_VIAL    = os.path.join(BASE_DIR, "data", "red_vial_huamanga_estructurado.csv")
OUT_CSV     = os.path.join(BASE_DIR, "data", "trafico_vehicular_huamanga.csv")
TARGET_ROWS  = 700_000              # Objetivo de registros a generar
FECHA_INICIO = date(2024, 1, 1)
FECHA_FIN    = date(2025, 12, 31)   # datos históricos 2024+2025 → modelo predice 2026

# ══════════════════════════════════════════════════════════════════════════════
# FESTIVIDADES REALES DE HUAMANGA / AYACUCHO 2024-2026
# Diccionario: fecha → (nombre_del_evento, factor_multiplicador)
# Factor: cuántas veces se multiplica el tráfico normal ese día.
#   1.0 = día normal sin cambios
#   2.5 = tráfico 2.5 veces mayor que un día normal
#   3.0 = el máximo (Nochevieja, Domingo de Resurrección)
#   0.7 = menos tráfico que lo normal (Año Nuevo: la gente descansa)
# ══════════════════════════════════════════════════════════════════════════════
FESTIVIDADES = {
    # ── ENERO ─────────────────────────────────────────────────────────────────
    date(2024,  1,  1): ("Año Nuevo",                    0.7),  # gente en casa tras fiesta
    date(2024,  1,  6): ("Bajada de Reyes",              1.6),
    date(2024,  1,  7): ("Bajada de Reyes",              1.5),
    date(2024,  1,  8): ("Bajada de Reyes",              1.5),
    date(2024,  1,  9): ("Bajada de Reyes",              1.5),
    date(2024,  1, 20): ("San Sebastián",                1.4),

    # ── FEBRERO — Carnaval Ayacuchano 2024 (10-14 feb, 40mil visitantes) ─────
    date(2024,  2, 10): ("Carnaval Ayacuchano",          2.0),
    date(2024,  2, 11): ("Carnaval Ayacuchano",          2.2),
    date(2024,  2, 12): ("Carnaval Ayacuchano",          2.3),
    date(2024,  2, 13): ("Carnaval Ayacuchano",          2.4),
    # 14 feb = cierre del Carnaval + San Valentín → doble efecto
    date(2024,  2, 14): ("San Valentín / Cierre Carnaval", 2.8),

    # ── MARZO / ABRIL — Semana Santa 2024 (Easter = 31 marzo) ────────────────
    date(2024,  3, 24): ("Domingo de Ramos",             1.8),
    date(2024,  3, 25): ("Semana Santa",                 1.9),
    date(2024,  3, 26): ("Semana Santa",                 2.0),
    date(2024,  3, 27): ("Semana Santa",                 2.0),
    date(2024,  3, 28): ("Jueves Santo",                 2.3),
    date(2024,  3, 29): ("Viernes Santo",                2.8),
    date(2024,  3, 30): ("Sábado de Gloria",             2.1),
    date(2024,  3, 31): ("Domingo de Resurrección",      3.0),
    date(2024,  4,  1): ("Semana Santa",                 1.9),
    date(2024,  4,  2): ("Semana Santa",                 1.7),

    # ── ABRIL — Aniversario de Huamanga (fundación 25 abr 1540) ──────────────
    date(2024,  4, 19): ("Semana Aniversario Huamanga",  1.5),
    date(2024,  4, 20): ("Semana Aniversario Huamanga",  1.6),
    date(2024,  4, 21): ("Semana Aniversario Huamanga",  1.6),
    date(2024,  4, 22): ("Semana Aniversario Huamanga",  1.7),
    date(2024,  4, 23): ("Semana Aniversario Huamanga",  1.8),
    date(2024,  4, 24): ("Víspera Aniversario Huamanga", 2.0),
    date(2024,  4, 25): ("Aniversario Huamanga 484°",    2.5),
    date(2024,  4, 26): ("Aniversario Huamanga 484°",    1.8),

    # ── MAYO ──────────────────────────────────────────────────────────────────
    date(2024,  5,  3): ("Cruz de Mayo",                 1.5),
    date(2024,  5, 12): ("Día de la Madre",              2.2),  # 2do domingo mayo

    # ── JUNIO ─────────────────────────────────────────────────────────────────
    date(2024,  5, 30): ("Corpus Christi",               1.5),  # 60 días después de Pascua
    date(2024,  6, 16): ("Día del Padre",                2.0),  # 3er domingo junio

    # ── JULIO — Fiestas Patrias ───────────────────────────────────────────────
    date(2024,  7, 27): ("Víspera Fiestas Patrias",      1.8),
    date(2024,  7, 28): ("Fiestas Patrias",              2.5),
    date(2024,  7, 29): ("Fiestas Patrias",              2.5),

    # ── AGOSTO — Yaku Raymi ───────────────────────────────────────────────────
    date(2024,  8, 24): ("Yaku Raymi",                   1.4),
    date(2024,  8, 25): ("Yaku Raymi",                   1.5),

    # ── SEPTIEMBRE — Señor de Quinuapata (evento más grande de Huamanga) ─────
    date(2024,  9, 12): ("Señor de Quinuapata",          1.8),
    date(2024,  9, 13): ("Señor de Quinuapata",          2.0),
    date(2024,  9, 14): ("Señor de Quinuapata",          2.2),
    date(2024,  9, 15): ("Señor de Quinuapata",          2.5),  # día central
    date(2024,  9, 16): ("Señor de Quinuapata",          2.0),

    # ── OCTUBRE / NOVIEMBRE ───────────────────────────────────────────────────
    date(2024, 10, 31): ("Halloween",                    1.6),
    date(2024, 11,  1): ("Todos los Santos",             1.8),
    date(2024, 11,  2): ("Día de los Difuntos",          1.8),

    # ── DICIEMBRE ─────────────────────────────────────────────────────────────
    date(2024, 12,  9): ("Batalla de Ayacucho 200°",     2.2),  # efeméride histórica nacional
    date(2024, 12, 24): ("Nochebuena",                   2.2),
    date(2024, 12, 25): ("Navidad",                      1.5),  # gente en casa
    date(2024, 12, 26): ("Navidad",                      1.8),
    # 31 dic = noche de fiesta → tráfico muy alto; 1 ene = gente descansando → bajo
    date(2024, 12, 31): ("Nochevieja",                   3.0),

    # ══════════════════════════════════════════════════════════════════════════
    # FESTIVIDADES 2025
    # ══════════════════════════════════════════════════════════════════════════

    # ── ENERO 2025 ────────────────────────────────────────────────────────────
    date(2025,  1,  1): ("Año Nuevo",                    0.7),  # gente en casa tras fiesta
    date(2025,  1,  6): ("Bajada de Reyes",              1.6),
    date(2025,  1,  7): ("Bajada de Reyes",              1.5),
    date(2025,  1,  8): ("Bajada de Reyes",              1.5),
    date(2025,  1,  9): ("Bajada de Reyes",              1.5),
    date(2025,  1, 20): ("San Sebastián",                1.4),

    # ── FEBRERO / MARZO — Carnaval Ayacuchano 2025 (1-5 mar) ─────────────────
    date(2025,  3,  1): ("Carnaval Ayacuchano",          2.0),
    date(2025,  3,  2): ("Carnaval Ayacuchano",          2.2),
    date(2025,  3,  3): ("Carnaval Ayacuchano",          2.3),
    date(2025,  3,  4): ("Carnaval Ayacuchano",          2.4),
    date(2025,  3,  5): ("Cierre Carnaval Ayacuchano",   2.8),

    # ── ABRIL — Semana Santa 2025 (Pascua = 20 abr) ───────────────────────────
    date(2025,  4, 13): ("Domingo de Ramos",             1.8),
    date(2025,  4, 14): ("Semana Santa",                 1.9),
    date(2025,  4, 15): ("Semana Santa",                 2.0),
    date(2025,  4, 16): ("Semana Santa",                 2.0),
    date(2025,  4, 17): ("Jueves Santo",                 2.3),
    date(2025,  4, 18): ("Viernes Santo",                2.8),
    date(2025,  4, 19): ("Sábado de Gloria",             2.1),
    date(2025,  4, 20): ("Domingo de Resurrección",      3.0),
    date(2025,  4, 21): ("Semana Santa",                 1.9),
    date(2025,  4, 22): ("Semana Santa",                 1.7),

    # ── ABRIL — Aniversario de Huamanga 485° ─────────────────────────────────
    date(2025,  4, 23): ("Semana Aniversario Huamanga",  1.8),
    date(2025,  4, 24): ("Víspera Aniversario Huamanga", 2.0),
    date(2025,  4, 25): ("Aniversario Huamanga 485°",    2.5),
    date(2025,  4, 26): ("Aniversario Huamanga 485°",    1.8),

    # ── MAYO 2025 ─────────────────────────────────────────────────────────────
    date(2025,  5,  3): ("Cruz de Mayo",                 1.5),
    date(2025,  5, 11): ("Día de la Madre",              2.2),  # 2do domingo may 2025

    # ── JUNIO 2025 ────────────────────────────────────────────────────────────
    date(2025,  6, 15): ("Día del Padre",                2.0),  # 3er domingo jun 2025
    date(2025,  6, 19): ("Corpus Christi",               1.5),  # 60 días post-Pascua

    # ── JULIO 2025 — Fiestas Patrias ─────────────────────────────────────────
    date(2025,  7, 27): ("Víspera Fiestas Patrias",      1.8),
    date(2025,  7, 28): ("Fiestas Patrias",              2.5),
    date(2025,  7, 29): ("Fiestas Patrias",              2.5),

    # ── AGOSTO 2025 — Yaku Raymi ─────────────────────────────────────────────
    date(2025,  8, 24): ("Yaku Raymi",                   1.4),
    date(2025,  8, 25): ("Yaku Raymi",                   1.5),

    # ── SEPTIEMBRE 2025 — Señor de Quinuapata ────────────────────────────────
    date(2025,  9, 12): ("Señor de Quinuapata",          1.8),
    date(2025,  9, 13): ("Señor de Quinuapata",          2.0),
    date(2025,  9, 14): ("Señor de Quinuapata",          2.2),
    date(2025,  9, 15): ("Señor de Quinuapata",          2.5),
    date(2025,  9, 16): ("Señor de Quinuapata",          2.0),

    # ── OCTUBRE / NOVIEMBRE 2025 ──────────────────────────────────────────────
    date(2025, 10, 31): ("Halloween",                    1.6),
    date(2025, 11,  1): ("Todos los Santos",             1.8),
    date(2025, 11,  2): ("Día de los Difuntos",          1.8),

    # ── DICIEMBRE 2025 ────────────────────────────────────────────────────────
    date(2025, 12,  9): ("Batalla de Ayacucho 201°",     2.2),
    date(2025, 12, 24): ("Nochebuena",                   2.2),
    date(2025, 12, 25): ("Navidad",                      1.5),
    date(2025, 12, 26): ("Navidad",                      1.8),
    date(2025, 12, 31): ("Nochevieja",                   3.0),

    # ══════════════════════════════════════════════════════════════════════════
    # FESTIVIDADES 2026 (hasta 17 abr — fecha de corte del dataset)
    # ══════════════════════════════════════════════════════════════════════════

    # ── ENERO 2026 ────────────────────────────────────────────────────────────
    date(2026,  1,  1): ("Año Nuevo",                    0.7),
    date(2026,  1,  6): ("Bajada de Reyes",              1.6),
    date(2026,  1,  7): ("Bajada de Reyes",              1.5),
    date(2026,  1,  8): ("Bajada de Reyes",              1.5),
    date(2026,  1,  9): ("Bajada de Reyes",              1.5),
    date(2026,  1, 20): ("San Sebastián",                1.4),

    # ── FEBRERO — Carnaval Ayacuchano 2026 (3-18 feb, pico 14 feb) ───────────
    date(2026,  2,  3): ("Carnaval Ayacuchano",          1.6),
    date(2026,  2,  7): ("Carnaval Ayacuchano",          1.8),
    date(2026,  2,  8): ("Carnaval Ayacuchano",          1.9),
    date(2026,  2, 10): ("Carnaval Ayacuchano",          2.0),
    date(2026,  2, 11): ("Carnaval Ayacuchano",          2.2),
    date(2026,  2, 12): ("Carnaval Ayacuchano",          2.3),
    date(2026,  2, 13): ("Carnaval Ayacuchano",          2.4),
    date(2026,  2, 14): ("San Valentín / Carnaval",      2.8),
    date(2026,  2, 15): ("Carnaval Ayacuchano",          2.3),
    date(2026,  2, 16): ("Carnaval Ayacuchano",          2.1),
    date(2026,  2, 17): ("Carnaval Ayacuchano",          1.8),
    date(2026,  2, 18): ("Carnaval Ayacuchano",          1.6),

    # ── MARZO / ABRIL — Semana Santa 2026 (Pascua = 5 abr) ───────────────────
    date(2026,  3, 29): ("Domingo de Ramos",             1.8),
    date(2026,  3, 30): ("Semana Santa",                 1.9),
    date(2026,  3, 31): ("Semana Santa",                 2.0),
    date(2026,  4,  1): ("Semana Santa",                 2.0),
    date(2026,  4,  2): ("Jueves Santo",                 2.3),
    date(2026,  4,  3): ("Viernes Santo",                2.8),
    date(2026,  4,  4): ("Sábado de Gloria",             2.1),
    date(2026,  4,  5): ("Domingo de Resurrección",      3.0),
    date(2026,  4,  6): ("Semana Santa",                 1.9),
    date(2026,  4,  7): ("Semana Santa",                 1.7),
}

# Nombres de días en español para etiquetar los registros
DIAS_ES = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"]

# Tipos de vehículos que circulan en Huamanga
TIPOS_VEHICULO = ["auto", "moto", "mototaxi", "bus", "camion", "combi", "bicicleta"]

# Proporción de cada tipo de vehículo en el tráfico (debe sumar 1.0)
# Basado en el parque automotor registrado en Ayacucho
PESO_VEHICULO = {
    "auto":      0.26,
    "moto":      0.18,
    "mototaxi":  0.24,   # 2do más frecuente en Huamanga — vehículo icónico
    "combi":     0.16,
    "bus":       0.08,
    "camion":    0.04,
    "bicicleta": 0.04,
}

# Mototaxi: horario muy activo 6h-22h, casi nulo de 0h-5h
FLUJO_MOTOTAXI = {
     0:  1,  1:  0,  2:  0,  3:  0,  4:  1,  5:  4,
     6: 18,  7: 32,  8: 38,  9: 28,
    10: 22, 11: 20, 12: 30, 13: 26,
    14: 20, 15: 19, 16: 25, 17: 38,
    18: 48, 19: 40, 20: 30, 21: 22,
    22: 12, 23:  5,
}

# Factor base de mototaxi por tipo de vía (más activo en vías secundarias/terciarias)
FACTOR_MOTOTAXI_VIA = {
    "trunk": 2.0, "trunk_link": 1.8,
    "primary": 3.0, "primary_link": 2.5,
    "secondary": 4.0, "secondary_link": 3.5,  # máximo en secundarias (mercados)
    "tertiary": 3.5, "tertiary_link": 3.0,
    "unclassified": 2.5, "residential": 2.0,
    "living_street": 1.5, "service": 1.2,
    "pedestrian": 0.5, "track": 0.3,
    "footway": 0.1, "cycleway": 0.2,
    "path": 0.1, "steps": 0.1,
    "road": 2.0,
}

# ══════════════════════════════════════════════════════════════════════════════
# FACTOR DE TRÁFICO POR TIPO DE VÍA
# Cuánto tráfico base tiene cada clasificación OSM respecto a una calle residencial.
# "trunk" (carretera principal) tiene 4.5x más tráfico que una calle residencial.
# ══════════════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════════
# PATRONES HORARIOS REALISTAS
# Basado en: horas pico Perú (AAP, Municipalidad Lima) + datos del usuario
#
# DÍAS DE SEMANA (Lunes–Viernes):
#   Pico mañana  → 7h, 8h (máximo), 9h   (inicio trabajo/colegio)
#   Pico mediodía→ 12h, 13h              (almuerzo, salida colegio)
#   Pico tarde   → 17h, 18h (máximo), 19h (salida trabajo, hasta 7:30pm)
#   Madrugada    → 1h, 2h, 3h           (mínimo absoluto)
#
# FINES DE SEMANA (Sábado–Domingo):
#   Sin pico mañana fuerte, tarde más activa, noche más animada
# ══════════════════════════════════════════════════════════════════════════════
FLUJO_SEMANA = {   # Lunes – Viernes
     0:  2,  1:  1,  2:  1,  3:  1,  4:  3,  5:  8,
     6: 16,  7: 34,  8: 42,  9: 30,
    10: 19, 11: 17, 12: 27, 13: 23,
    14: 16, 15: 15, 16: 20, 17: 34,
    18: 44, 19: 36, 20: 20, 21: 13,
    22:  7, 23:  4,
}

FLUJO_FINDE = {    # Sábado – Domingo
     0:  4,  1:  2,  2:  1,  3:  1,  4:  2,  5:  5,
     6:  9,  7: 15,  8: 22,  9: 26,
    10: 24, 11: 22, 12: 24, 13: 22,
    14: 20, 15: 20, 16: 22, 17: 30,
    18: 36, 19: 32, 20: 26, 21: 20,
    22: 13, 23:  8,
}

FACTOR_VIA = {
    "trunk":          4.5, "trunk_link":     3.5,
    "primary":        4.0, "primary_link":   3.2,
    "secondary":      3.0, "secondary_link": 2.5,
    "tertiary":       2.2, "tertiary_link":  2.0,
    "unclassified":   1.5, "residential":    1.0,
    "living_street":  0.8, "service":        0.7,
    "pedestrian":     0.4, "track":          0.3,
    "footway":        0.2, "cycleway":       0.3,
    "path":           0.2, "steps":          0.1,
    "road":           1.2,
}


# Vías de alta prioridad — reciben mayor peso de tráfico (calles más transitadas de Huamanga)
VIAS_ALTA_PRIORIDAD = {
    # Centro histórico — máximo flujo
    # Centro histórico (nombres exactos del mapa OSM)
    "Jirón Bellido", "Jirón Callao", "Jirón Lima", "Jirón Cusco",
    "Jirón Asamblea", "Jirón San Martín", "Jirón Tres Máscaras",
    "Jirón Grau", "28 de Julio", "2 de Mayo",
    "9 de Diciembre", "Jirón Libertad", "Jirón Sucre",
    "Jirón Bolívar", "Jirón Ayacucho", "Jirón Pizarro",
    "Garcilaso de la Vega", "San Juan de Dios",
    "Jirón Quinua", "Avenida Quinua", "Jirón Huanta",
    # Avenidas principales
    "Avenida Independencia", "Avenida Mariscal Cáceres",
    "Avenida Ramón Castilla", "Avenida Andrés Avelino Cáceres",
    "Avenida Los Incas", "Avenida Ejército", "Avenida Cultura",
    "Avenida Cusco", "Avenida Universitaria", "Avenida Los Libertadores",
    "Avenida Venezuela", "Avenida 26 de Enero", "Avenida 26 de Octubre",
    "Avenida Alameda Andrés Vivanco Amorín",
    # Carreteras
    "Carretera a Huanta", "Carretera a Quinua",
    "Vía de Evitamiento", "Vía de los Libertadores",
    "Carretera Longitudinal de la Sierra Sur",
}

# Nombres a excluir definitivamente
NOMBRES_INVALIDOS = {
    "", "Sin nombre", "sin nombre", "sah", "Caseta serenazgo",
    "sendero de puerta", "Avenida Circulación", "Av. Circunvalación",
    "Avenida Ena Ce", "Avenida Pura Vida", "Avenida Vandelirios",
    "Avenida Sanabmamba", "Av. Viña del Mar",
    # Escaleras, senderos y pasajes peatonales verificados en OSM
    "Calle Atalaya", "Jirón A. Ugarte", "Jirón Centenario", "Jirón Glorieta",
    "Jirón Huancayo", "Jirón Intihuatana", "Jirón J. C. Ríos", "Jirón Las Flores",
    "Jirón Puca Puca", "Pasaje Bolognesi", "Pasaje Gordillo", "Pasaje J. Gordillo",
    "Pasaje Las Flores", "Pasaje T. Bellido", "Prolongación Santa Rosa",
    # Duplicado — usar "Carretera Longitudinal de la Sierra Sur"
    "Longitudinal de la Sierra Sur",
}
# Tipos de vía no vehiculares — excluir aunque pasen otros filtros
_TIPOS_NO_VEHICULARES = {"steps","footway","path","pedestrian","cycleway","track","bridleway"}
# Patrón para códigos de ruta MTC/regional (AY-713, PE-3S, etc.) — no son nombres de vías urbanas
_RE_CODIGO_RUTA = re.compile(r'^[A-Z]{2}-\d+', re.IGNORECASE)

# Tipos de vía que tienen tráfico real urbano (excluir peatonales, senderos, etc.)
TIPOS_URBANOS = {
    "motorway","motorway_link","trunk","trunk_link",
    "primary","primary_link","secondary","secondary_link",
    "tertiary","tertiary_link","unclassified","residential",
    "living_street","road","service",
}

def _peso_via(row: dict) -> float:
    """
    Calcula el peso de muestreo de una vía para la generación de registros.
    Las vías principales y de mayor longitud tienen más probabilidad de
    aparecer en el dataset, reflejando que concentran más tráfico real.
    """
    nombre   = row.get("nombre_via", "") or ""
    tipo_osm = row.get("tipo_via", "residential") or "residential"
    longitud = float(row.get("longitud", 300) or 300)

    # Peso base por tipo OSM
    base = {
        "motorway":3.5,"trunk":3.0,"primary":2.8,"secondary":2.2,
        "tertiary":1.5,"unclassified":1.2,"residential":1.0,
        "living_street":0.8,"service":0.6,"road":1.0,
    }.get(tipo_osm, 1.0)

    # Boost si es vía de alta prioridad
    if nombre in VIAS_ALTA_PRIORIDAD:
        base *= 2.5

    # Boost leve por longitud (vías más largas tienen más tráfico)
    base *= max(0.5, min(2.0, longitud / 500))

    return base

def load_vias(path: str) -> list[dict]:
    """
    Carga las vías vehiculares reales de Huamanga desde el CSV de OpenStreetMap.
    Filtra vías peatonales (escaleras, senderos, ciclovías) y nombres inválidos.
    Devuelve una sola entrada por nombre de vía (la de mayor longitud).
    """
    with open(path, encoding="utf-8-sig") as f:
        todas = list(csv.DictReader(f))

    vistas: dict[str, dict] = {}
    for row in todas:
        nombre = (row.get("nombre_via") or "").strip()
        tipo   = (row.get("tipo_via")   or "residential").strip()

        if nombre in NOMBRES_INVALIDOS:
            continue
        if not nombre:
            continue
        if _RE_CODIGO_RUTA.match(nombre):
            continue
        if tipo in _TIPOS_NO_VEHICULARES:
            continue
        if tipo not in TIPOS_URBANOS:
            continue
        # Una entrada por nombre único (la de mayor longitud)
        if nombre not in vistas:
            vistas[nombre] = row
        else:
            try:
                if float(row.get("longitud") or 0) > float(vistas[nombre].get("longitud") or 0):
                    vistas[nombre] = row
            except ValueError:
                pass

    result = list(vistas.values())
    print(f"  Vías reales de Huamanga cargadas: {len(result)}")
    return result


def calcular_cantidad(tipo_via: str, hora: int, tipo_veh: str,
                      factor_festivo: float, es_finde: bool) -> int:
    """
    Calcula la cantidad de vehículos de un tipo para una vía, hora y día dados.
    Aplica la fórmula:
      cantidad = flujo_horario × factor_vía × peso_vehículo × factor_festivo × ruido_aleatorio
    El mototaxi usa su propio patrón porque opera diferente al resto de vehículos.
    El ruido aleatorio (±30%) simula la variabilidad natural del tráfico real.
    """
    if tipo_veh == "mototaxi":
        # Flujo propio del mototaxi — no sigue el patrón general
        base_mt = FLUJO_MOTOTAXI.get(hora, 2)
        fvia_mt = FACTOR_MOTOTAXI_VIA.get(tipo_via, 1.5)
        # En festivos el mototaxi duplica: gente prefiere mototaxi en eventos masivos
        ff = factor_festivo * 2.0 if factor_festivo > 1.0 else 1.0
        ruido = random.uniform(0.75, 1.35)
        return max(0, round(base_mt * fvia_mt * ff * ruido))
    flujo_base = FLUJO_FINDE if es_finde else FLUJO_SEMANA
    base  = flujo_base.get(hora, 5)
    fvia  = FACTOR_VIA.get(tipo_via, 1.0)
    fveh  = PESO_VEHICULO.get(tipo_veh, 0.1)
    ruido = random.uniform(0.72, 1.38)
    return max(0, round(base * fvia * fveh * factor_festivo * ruido))


def generar_registros(vias: list[dict], n_target: int) -> list[dict]:
    """
    Genera todos los registros del dataset iterando día a día entre FECHA_INICIO y FECHA_FIN.
    Por cada día:
      1. Determina si es festivo y qué factor multiplicador aplica.
      2. Selecciona vías al azar con probabilidad proporcional a su peso de tráfico.
      3. Elige hora del día siguiendo los patrones horarios (pico mañana/tarde).
      4. Calcula la cantidad de vehículos con calcular_cantidad().
    Los días festivos generan más registros y sesgan las horas hacia la tarde-noche.
    """
    todos_los_dias = [
        FECHA_INICIO + timedelta(days=i)
        for i in range((FECHA_FIN - FECHA_INICIO).days + 1)
    ]

    pesos_via = [_peso_via(v) for v in vias]
    total_peso = sum(pesos_via)
    probs_via  = [p / total_peso for p in pesos_via]

    registros    = []
    id_registro  = 1
    reg_por_dia  = n_target // len(todos_los_dias)

    for dia in todos_los_dias:
        info_festivo  = FESTIVIDADES.get(dia)
        es_festivo    = info_festivo is not None
        nombre_evento = info_festivo[0] if info_festivo else "ninguno"
        factor_fest   = info_festivo[1] if info_festivo else 1.0

        dia_semana = dia.weekday()           # 0=Lun … 6=Dom
        nombre_dia = DIAS_ES[dia_semana]
        es_finde   = dia_semana >= 5

        # En festividades generar más registros (más actividad)
        multiplicador_registros = max(1.0, factor_fest * 0.8)
        n_dia = max(1, round(reg_por_dia * multiplicador_registros
                             * random.uniform(0.85, 1.15)))

        for _ in range(n_dia):
            via = random.choices(vias, weights=probs_via, k=1)[0]

            # En festividades sesgar las horas hacia la tarde-noche
            if es_festivo and factor_fest >= 2.0:
                # Más probabilidad de horas de tarde/noche en días festivos
                pesos_hora = []
                flujo = FLUJO_FINDE if es_finde else FLUJO_SEMANA
                for h in range(24):
                    w = flujo[h]
                    if h in (17, 18, 19, 20, 21, 22):
                        w *= 1.5   # reforzar noche festiva
                    pesos_hora.append(w)
                hora = random.choices(range(24), weights=pesos_hora, k=1)[0]
            else:
                flujo = FLUJO_FINDE if es_finde else FLUJO_SEMANA
                hora  = random.choices(range(24),
                                       weights=[flujo[h] for h in range(24)],
                                       k=1)[0]

            tipo_veh = random.choices(
                TIPOS_VEHICULO,
                weights=[PESO_VEHICULO[t] for t in TIPOS_VEHICULO],
            )[0]

            cantidad = calcular_cantidad(
                via.get("tipo_via", "residential"),
                hora, tipo_veh, factor_fest, es_finde,
            )

            registros.append({
                "id_registro":   id_registro,
                "id_via":        via["id"],
                "nombre_via":    via.get("nombre_via") or "Sin nombre",
                "fecha":         dia.isoformat(),
                "hora":          hora,
                "tipo_vehiculo": tipo_veh,
                "cantidad":      cantidad,
                "dia":           nombre_dia,
                "es_festivo":    "Sí" if es_festivo else "No",
                "evento":        nombre_evento,
            })
            id_registro += 1

    return registros


def save_csv(registros: list[dict], path: str):
    """Guarda los registros generados en un CSV con codificación UTF-8-BOM (compatible con Excel)."""
    fieldnames = [
        "id_registro","id_via","nombre_via","fecha","hora",
        "tipo_vehiculo","cantidad","dia","es_festivo","evento",
    ]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(registros)


def main():
    print("=" * 62)
    print(" FASE 1 v5 — GENERACIÓN DE TRÁFICO 2024-2025 (7 tipos incl. mototaxi)")
    print("=" * 62)

    print(f"Cargando red vial: {RED_VIAL}")
    vias = load_vias(RED_VIAL)
    print(f"  → {len(vias)} vías cargadas")

    print(f"Generando ~{TARGET_ROWS:,} registros...")
    registros = generar_registros(vias, TARGET_ROWS)
    print(f"  → {len(registros):,} registros generados")

    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    save_csv(registros, OUT_CSV)

    # ── Resumen ────────────────────────────────────────────────────────────────
    from collections import Counter
    festivos   = [r for r in registros if r["es_festivo"] == "Sí"]
    eventos_ct = Counter(r["evento"] for r in festivos)
    total_veh  = sum(r["cantidad"] for r in registros)

    print()
    print(f"  Registros totales   : {len(registros):,}")
    print(f"  Registros festivos  : {len(festivos):,} ({len(festivos)/len(registros)*100:.1f}%)")
    print(f"  Vehículos totales   : {total_veh:,}")
    print(f"  Festividades únicas : {len(eventos_ct)}")
    print()
    print("  Top festividades por registros:")
    for evento, cnt in sorted(eventos_ct.items(), key=lambda x: -x[1])[:10]:
        print(f"    {evento:<40} {cnt:>6} registros")

    # Verificar patrones horarios
    from collections import defaultdict
    por_hora_lv = defaultdict(list)
    for r in registros:
        if r["dia"] in ("Lunes","Martes","Miércoles","Jueves","Viernes") and r["es_festivo"] == "No":
            por_hora_lv[r["hora"]].append(r["cantidad"])
    print()
    print("  Promedio por hora (días de semana, no festivos):")
    for h in [7, 8, 9, 12, 13, 17, 18, 19]:
        vals = por_hora_lv[h]
        prom = sum(vals) / len(vals) if vals else 0
        print(f"    {h:02d}h → {prom:.1f} veh/registro")

    # Verificar distribución de rutas urbanas
    from collections import Counter
    ct_veh = Counter(r["tipo_vehiculo"] for r in registros)
    print()
    print("  Distribución por tipo de vehículo:")
    for tv in TIPOS_VEHICULO:
        cnt = ct_veh.get(tv, 0)
        pct = cnt / len(registros) * 100
        print(f"    {tv:<14} {cnt:>7,}  ({pct:5.1f}%)")

    print()
    print(f"[OK] Fase 1 v4 completada  ({FECHA_INICIO} → {FECHA_FIN})")


if __name__ == "__main__":
    main()
