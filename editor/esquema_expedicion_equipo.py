"""Esquema del editor para equipo y logística de expedición (expedicion_equipo.py)."""
from juego.i18n import tr
from juego import expedicion_equipo
from .esquema_ganaderia import _campos

_NUM = {
    "salario_base": (tr("Salario base de reclutamiento"), tr("Euros"), 0, 2000),
    "carga_base_miembro": (tr("Capacidad base por miembro"), tr("Kilos"), 1, 100),
    "carga_extra_porteador": (tr("Capacidad extra de porteador"), tr("Kilos"), 0, 100),
    "moral_baja_umbral": (tr("Umbral de moral baja"), tr("Puntos"), 0, 100),
    "precio_racion": (tr("Precio por ración de campamento"), tr("Euros"), 0, 200),
}
ESQUEMAS = {
    "ajuste_expedicion_equipo": {
        "titulo": tr("Equipo y logística de expedición"),
        "campos": _campos(expedicion_equipo.AJ, _NUM),
    }
}
SECCIONES = [("expedicion_equipo", tr("Equipo de expedición"), "ajuste_expedicion_equipo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
