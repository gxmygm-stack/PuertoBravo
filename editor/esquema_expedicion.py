"""Esquema del editor para el motor de exploración subterránea (expedicion.py)."""
from juego.i18n import tr
from juego import expedicion
from .esquema_ganaderia import _campos, _HORAS

_NUM = {
    "turnos_base": (tr("Turnos disponibles por exploración"), tr("Turnos"), 1, 100),
    "horas_sala": (tr("Horas al cambiar de sala"), _HORAS, 0, 12),
    "horas_registro": (tr("Horas al registrar una sala"), _HORAS, 0, 12),
    "calor_extraccion": (tr("Calor policial por liquidar piezas"), tr("Puntos"), 0, 100),
    "valor_pieza_base": (tr("Valor base por pieza extraída"), tr("Euros"), 1, 5000),
}
ESQUEMAS = {
    "ajuste_expedicion": {
        "titulo": tr("Exploración subterránea por salas y pisos"),
        "campos": _campos(expedicion.AJ, _NUM),
    }
}
SECCIONES = [("expedicion", tr("Exploración subterránea"), "ajuste_expedicion")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
