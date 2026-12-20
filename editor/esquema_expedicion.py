"""Esquema del editor para el motor de exploración subterránea (expedicion.py)."""
from juego.i18n import tr
from juego import expedicion
from .esquema_ganaderia import _campos, c, _HORAS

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
    },
    "sitio_expedicion": {
        "titulo": tr("Sitio subterráneo de expedición"),
        "campos": [
            c("id", tr("Identificador"), "texto", tr("Identificador único del sitio.")),
            c("nombre", tr("Nombre"), "texto", tr("Nombre visible del sitio.")),
            c("profundidad", tr("Profundidad (pisos)"), "entero", tr("Niveles de profundidad."), min=1, max=20),
            c("entrada", tr("Sala de entrada"), "texto", tr("Identificador de la sala inicial.")),
            c("salas", tr("Salas, pisos y conexiones"), "texto", tr("Diccionario de salas con nombre, piso, conexiones y botín.")),
        ],
    },
}
SECCIONES = [
    ("expedicion", tr("Exploración subterránea"), "ajuste_expedicion"),
    ("sitios_expedicion", tr("Sitios de expedición"), "sitio_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
