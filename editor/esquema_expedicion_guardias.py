"""Esquema del editor para guardianes y jefes de expedición (expedicion_guardias.py)."""
from juego.i18n import tr
from juego import expedicion_guardias
from .esquema_ganaderia import _campos, c

_NUM = {
    "vida_base_jefe": (tr("Vida base de un guardián o jefe"), tr("Puntos"), 10, 1000),
    "escala_profundidad": (tr("Vida extra por nivel de profundidad"), tr("Puntos"), 0, 500),
    "dano_ataque": (tr("Daño base por ataque"), tr("Puntos"), 1, 200),
    "bonus_debilidad": (tr("Daño extra al usar debilidad"), tr("Puntos"), 0, 200),
    "dano_retirada": (tr("Daño al retirarse de un encuentro"), tr("Puntos"), 0, 100),
}
ESQUEMAS = {
    "ajuste_expedicion_guardias": {
        "titulo": tr("Guardianes y jefes subterráneos"),
        "campos": _campos(expedicion_guardias.AJ, _NUM),
    },
    "guardia_expedicion": {
        "titulo": tr("Perfil de guardián o jefe subterráneo"),
        "campos": [
            c("id", tr("Identificador"), "texto", tr("Identificador único del perfil.")),
            c("nombre", tr("Nombre"), "texto", tr("Nombre visible del guardián.")),
            c("debilidad", tr("Debilidad"), "texto", tr("Recurso que inflige daño extra (luz, fuego, sonido...).")),
        ],
    },
}
SECCIONES = [
    ("expedicion_guardias", tr("Guardianes subterráneos"), "ajuste_expedicion_guardias"),
    ("guardias_expedicion", tr("Perfiles de guardián"), "guardia_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
