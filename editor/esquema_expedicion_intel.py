"""Esquema del editor para inteligencia, facciones y ganchos de serie (expedicion_intel.py)."""
from juego.i18n import tr
from juego import expedicion_intel
from .esquema_ganaderia import _campos

_NUM = {
    "fragmentos_para_sitio": (tr("Fragmentos de mapa para localizar un sitio"), tr("Fragmentos"), 1, 20),
    "precio_permiso": (tr("Precio del permiso legal de prospección"), tr("Euros"), 0, 5000),
    "avance_rival_turno": (tr("Avance de equipo rival por evento (%)"), tr("Porcentaje"), 1, 100),
    "calor_sin_permiso": (tr("Calor policial por excavar sin permiso"), tr("Puntos"), 0, 100),
}
ESQUEMAS = {
    "ajuste_expedicion_intel": {
        "titulo": tr("Prospección, facciones y ganchos de serie"),
        "campos": _campos(expedicion_intel.AJ, _NUM),
    }
}
SECCIONES = [("expedicion_intel", tr("Inteligencia y facciones"), "ajuste_expedicion_intel")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
