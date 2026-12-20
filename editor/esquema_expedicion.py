"""Esquema del editor para el motor de exploración subterránea (expedicion.py)."""
from juego.i18n import tr
from juego import expedicion
from .esquema_ganaderia import _campos, c, _HORAS

_NUM = {
    "turnos_base": (tr("Turnos disponibles por exploración"), tr("Turnos"), 1, 100),
    "horas_sala": (tr("Horas al cambiar de sala"), _HORAS, 0, 12),
    "horas_registro": (tr("Horas al registrar una sala"), _HORAS, 0, 12),
    "horas_salida": (tr("Horas al salir a la superficie"), _HORAS, 0, 12),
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
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True, ayuda=tr("Identificador único del sitio.")),
            c("nombre", tr("Nombre"), req=True, ayuda=tr("Nombre visible del sitio.")),
            c("lugar", tr("Lugar o tipo de lugar donde aparece"), ayuda=tr("Identificador o tipo de lugar; vacío para que aparezca en cualquier lugar permitido.")),
            c("profundidad", tr("Profundidad (pisos)"), "entero", tr("Niveles de profundidad."), minimo=1, maximo=20, defecto=1),
            c("entrada", tr("Sala de entrada"), req=True, ayuda=tr("Identificador de la sala inicial.")),
            c("protegido", tr("Sitio protegido"), "si_no", tr("Expoliarlo sin permiso genera delito y reduce el botín a fondos auditados ilegales.")),
            c("salas", tr("Salas, pisos y conexiones"), "lista", tr("Cada sala con su piso, conexiones, salida, atajo y botín."), sub="sala_expedicion", req=True),
        ],
    },
    "sala_expedicion": {
        "titulo": tr("Sala de expedición"),
        "resumen": lambda d: tr("{n} (nivel {p})").format(n=d.get("nombre", "?"), p=d.get("piso", 0)),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("piso", tr("Nivel o piso"), "entero", tr("0 es la entrada; los números mayores bajan."), minimo=0, maximo=20, defecto=0),
            c("conexiones", tr("Salas conectadas"), "textos", tr("Una por línea: identificador de cada sala conectada.")),
            c("salida", tr("Tiene salida a la superficie"), "si_no"),
            c("atajo", tr("Atajo de salida"), "si_no", tr("Al registrarla queda desbloqueada como salida directa.")),
            c("botin", tr("Piezas que guarda"), "textos", tr("Una por línea: identificador de una pieza del catálogo de botín.")),
            c("descripcion", tr("Descripción"), "largo", tr("Lo que se lee al entrar o consultar la sala.")),
        ],
    },
    "botin_expedicion": {
        "titulo": tr("Pieza de botín de expedición"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("valor", tr("Valor en euros"), "entero", tr("Lo que se paga al liquidarla."), minimo=0, maximo=1000000, defecto=50),
        ],
    },
}

SECCIONES = [
    ("expedicion", tr("Exploración subterránea"), "ajuste_expedicion"),
    ("sitios_expedicion", tr("Sitios de expedición"), "sitio_expedicion"),
    ("botin_expedicion", tr("Botín de expedición"), "botin_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES