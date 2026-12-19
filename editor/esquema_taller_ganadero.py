"""Esquema del editor para el taller ganadero (taller_ganadero.py)."""
from juego.i18n import tr
from juego import taller_ganadero
from .esquema_ganaderia import _campos, _HORAS

_NUM = {
    "despojos_por_cuero": (tr("Kilos de despojos por cuero"), tr("Kilos"), 1, 100),
    "precio_cuero": (tr("Precio del cuero"), tr("Euros"), 1, 500),
    "precio_pluma": (tr("Precio de la pluma"), tr("Euros"), 0.01, 50),
    "lana_por_tejido": (tr("Kilos de lana por tejido"), tr("Kilos"), 0.5, 50),
    "precio_tejido": (tr("Precio del tejido"), tr("Euros"), 1, 500),
    "horas_curtir": (tr("Horas que lleva curtir"), _HORAS, 0, 24),
    "horas_tejer": (tr("Horas que lleva tejer"), _HORAS, 0, 24),
    "plumas_ave": (tr("Plumas por ave al día"), tr("Número"), 0, 5),
}
ESQUEMAS = {"ajuste_taller_ganadero": {"titulo": tr("Taller ganadero: números y frases"), "campos": _campos(taller_ganadero.AJ, _NUM)}}
SECCIONES = [("taller_ganadero", tr("Taller ganadero"), "ajuste_taller_ganadero")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "ganaderia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
