"""Esquema del editor para despiece, sebo, biogás y forrajes (despiece_ganado.py)."""
from juego.i18n import tr
from juego import despiece_ganado
from .esquema_ganaderia import _campos, _HORAS

_NUM = {
    "horas_despiece": (tr("Horas de despiece de carne"), _HORAS, 0, 24),
    "horas_sebo": (tr("Horas para elaborar jabón de sebo"), _HORAS, 0, 24),
    "horas_biogas": (tr("Horas para fermentar biogás"), _HORAS, 0, 24),
    "horas_forraje": (tr("Horas para preparar heno o ensilaje"), _HORAS, 0, 24),
    "estiercol_por_biogas": (tr("Kilos de estiércol por bombona de biogás"), tr("Kilos"), 1, 200),
    "precio_solomillo": (tr("Precio del kilo de solomillo"), tr("Euros"), 0, 500),
    "precio_jamon_fresco": (tr("Precio del kilo de jamón fresco"), tr("Euros"), 0, 500),
    "precio_costillas": (tr("Precio del kilo de costillas"), tr("Euros"), 0, 500),
    "precio_visceras": (tr("Precio del kilo de vísceras"), tr("Euros"), 0, 500),
    "precio_sebo": (tr("Precio del kilo de sebo"), tr("Euros"), 0, 500),
    "precio_jabon_sebo": (tr("Precio de la pastilla de jabón de sebo"), tr("Euros"), 0, 500),
    "precio_biogas": (tr("Precio de la bombona de biogás"), tr("Euros"), 0, 500),
    "ahorro_pienso_heno": (tr("Kilos de pienso ahorrados por fardo de heno"), tr("Kilos"), 0, 50),
    "ahorro_pienso_ensilaje": (tr("Kilos de pienso ahorrados por fardo de ensilaje"), tr("Kilos"), 0, 50),
}
ESQUEMAS = {
    "ajuste_despiece_ganado": {
        "titulo": tr("Despiece, sebo, biogás y forrajes"),
        "campos": _campos(despiece_ganado.AJ, _NUM),
    }
}
SECCIONES = [("despiece_ganado", tr("Despiece y biogás"), "ajuste_despiece_ganado")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "ganaderia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
