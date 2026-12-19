"""Esquema del editor para vida rural doméstica, agroturismo y banda ancha (vida_rural_extra.py)."""
from juego.i18n import tr
from juego import vida_rural_extra
from .esquema_ganaderia import _campos, _HORAS

_NUM = {
    "raciones_lote": (tr("Raciones por lote de comida"), tr("Raciones"), 1, 20),
    "pago_agroturismo": (tr("Pago por jornada de agroturismo/cata"), tr("Euros"), 0, 1000),
    "precio_banda_ancha": (tr("Precio de instalar banda ancha rural"), tr("Euros"), 0, 2000),
    "calor_incidente": (tr("Calor policial por incidente sanitario privado"), tr("Puntos"), 0, 100),
    "horas_lote": (tr("Horas para preparar un lote"), _HORAS, 0, 12),
    "horas_cata": (tr("Horas de una cata de agroturismo"), _HORAS, 0, 12),
}
ESQUEMAS = {
    "ajuste_vida_rural_extra": {
        "titulo": tr("Vida rural, cocina y agroturismo"),
        "campos": _campos(vida_rural_extra.AJ, _NUM),
    }
}
SECCIONES = [("vida_rural_extra", tr("Agroturismo y cocina"), "ajuste_vida_rural_extra")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
