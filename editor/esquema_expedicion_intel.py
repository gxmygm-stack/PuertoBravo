"""Esquema del editor para inteligencia, facciones, sitios y ganchos de serie (expedicion_intel.py)."""
from juego.i18n import tr
from juego import expedicion_intel
from .esquema_ganaderia import _campos, c

_NUM = {
    "fragmentos_para_sitio": (tr("Fragmentos de mapa para localizar un sitio"), tr("Fragmentos"), 1, 20),
    "precio_permiso": (tr("Precio del permiso legal de prospección"), tr("Euros"), 0, 5000),
    "avance_rival_turno": (tr("Avance de equipo rival por evento (%)"), tr("Porcentaje"), 1, 100),
    "calor_sin_permiso": (tr("Calor policial por excavar sin permiso"), tr("Puntos"), 0, 100),
    "umbral_sitio": (tr("Progreso necesario para asegurar un sitio"), tr("Puntos"), 1, 1000),
    "avance_jugador_turno": (tr("Avance del jugador por exploración"), tr("Puntos"), 1, 1000),
    "reputacion_min": (tr("Reputación mínima con una facción"), tr("Puntos"), -100, 0),
    "reputacion_max": (tr("Reputación máxima con una facción"), tr("Puntos"), 1, 1000),
    "descuento_permiso_max_pct": (tr("Descuento máximo del permiso por reputación"), tr("Por ciento"), 0, 100),
    "reputacion_permiso_puntos": (tr("Reputación para el descuento máximo del permiso"), tr("Puntos"), 1, 1000),
    "reputacion_explorar": (tr("Reputación ganada o perdida al explorar un sitio"), tr("Puntos"), 0, 100),
}

ESQUEMAS = {
    "ajuste_expedicion_intel": {
        "titulo": tr("Prospección, facciones y ganchos de serie"),
        "campos": _campos(expedicion_intel.AJ, _NUM),
    },
    "faccion_expedicion": {
        "titulo": tr("Facción de la red de prospección"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
            c("tipo", tr("Tipo de facción"), ayuda=tr("academica, legal, mercado o criminal.")),
            c("legal", tr("Actúa dentro de la ley"), "si_no"),
            c("rep_inicial", tr("Reputación inicial"), "entero", tr("Puntos."), minimo=-100, maximo=100, defecto=0),
        ],
    },
    "sitio_intel": {
        "titulo": tr("Sitio de prospección"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
            c("tipo", tr("Tipo de sitio"), ayuda=tr("cripta, galeria, tuneles, ruinas...")),
            c("protegido", tr("Sitio protegido"), "si_no", tr("Excavar sin permiso aquí genera delito.")),
            c("faccion", tr("Facción vinculada"), ayuda=tr("Identificador de una facción del catálogo.")),
            c("dificultad", tr("Dificultad"), "entero", tr("De 1 a 5."), minimo=1, maximo=5, defecto=1),
            c("recompensa", tr("Recompensa al asegurarlo"), "entero", tr("En euros."), minimo=0, maximo=100000, defecto=0),
        ],
    },
    "capitulo_expedicion": {
        "titulo": tr("Capítulo de la serie"),
        "resumen": lambda d: tr("{n}: {t}").format(n=d.get("numero", "?"), t=d.get("titulo", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("numero", tr("Número de capítulo"), "entero", req=True, minimo=1, maximo=999, defecto=1),
            c("titulo", tr("Título"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
            c("sitio", tr("Sitio requerido"), ayuda=tr("Debe estar descubierto para jugar el capítulo.")),
            c("faccion", tr("Facción requerida"), ayuda=tr("Identificador de facción o vacío.")),
            c("rep_minima", tr("Reputación mínima"), "entero", tr("Con la facción requerida."), minimo=-100, maximo=100, defecto=0),
            c("recompensa", tr("Recompensa del capítulo"), "entero", tr("En euros; se paga una sola vez."), minimo=0, maximo=100000, defecto=0),
        ],
    },
}

SECCIONES = [
    ("expedicion_intel", tr("Inteligencia y facciones"), "ajuste_expedicion_intel"),
    ("facciones_expedicion", tr("Facciones de prospección"), "faccion_expedicion"),
    ("sitios_intel", tr("Sitios de prospección"), "sitio_intel"),
    ("capitulos_expedicion", tr("Capítulos de la serie"), "capitulo_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES