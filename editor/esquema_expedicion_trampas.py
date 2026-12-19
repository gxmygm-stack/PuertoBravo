"""Esquema del editor para trampas, mecanismos y equipo de exploración (expedicion_trampas.py)."""
from juego.i18n import tr
from juego import expedicion_trampas
from .esquema_ganaderia import _campos

_NUM = {
    "gasto_luz_turno": (tr("Consumo de batería por turno (%)"), tr("Porcentaje"), 1, 100),
    "dano_trampa": (tr("Daño al activar una trampa"), tr("Puntos"), 0, 100),
    "dano_exposicion": (tr("Daño por exposición ambiental"), tr("Puntos"), 0, 100),
    "ruido_desarme_fallo": (tr("Ruido al fallar un desarme"), tr("Puntos"), 0, 100),
    "ruido_palanca": (tr("Ruido al forzar un mecanismo"), tr("Puntos"), 0, 100),
}
ESQUEMAS = {
    "ajuste_expedicion_trampas": {
        "titulo": tr("Trampas, mecanismos y equipo de exploración"),
        "campos": _campos(expedicion_trampas.AJ, _NUM),
    }
}
SECCIONES = [("expedicion_trampas", tr("Trampas y equipo"), "ajuste_expedicion_trampas")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
