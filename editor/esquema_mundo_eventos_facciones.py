"""Esquema del editor para eventos globales multifase y bus de facciones."""
from juego.i18n import tr
from juego import mundo_eventos_facciones
from .esquema_ganaderia import _campos

_NUM = {
    "propagacion_aliado_pct": (tr("Propagación a facciones aliadas (%)"), tr("Porcentaje"), 0, 100),
    "propagacion_rival_pct": (tr("Propagación inversa a facciones rivales (%)"), tr("Porcentaje"), 0, 100),
}
ESQUEMAS = {
    "ajuste_mundo_eventos_facciones": {
        "titulo": tr("Eventos globales multifase y bus de facciones"),
        "campos": _campos(mundo_eventos_facciones.AJ, _NUM),
    }
}
SECCIONES = [("mundo_eventos_facciones", tr("Eventos y facciones"), "ajuste_mundo_eventos_facciones")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
