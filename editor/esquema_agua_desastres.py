"""Esquema del editor para agua de riego y desastres agrarios (agua_desastres.py)."""
from juego.i18n import tr
from juego import agua_desastres
from .esquema_ganaderia import _campos

_NUM = {
    "precio_derecho_agua": (tr("Precio de ampliar la concesión de agua"), tr("Euros"), 0, 5000),
    "extra_agua": (tr("Metros cúbicos añadidos por concesión"), tr("m³"), 1, 1000),
    "precio_goteo": (tr("Precio del riego por goteo"), tr("Euros"), 0, 5000),
    "precio_malla_granizo": (tr("Precio de las mallas antigranizo"), tr("Euros"), 0, 5000),
    "precio_helada": (tr("Precio de la protección contra heladas"), tr("Euros"), 0, 5000),
    "precio_seguro": (tr("Precio del seguro agrario"), tr("Euros"), 0, 5000),
    "indemnizacion_base": (tr("Indemnización base del seguro"), tr("Euros"), 0, 10000),
    "gasto_riego_normal": (tr("Consumo de riego normal"), tr("m³"), 1, 200),
    "gasto_riego_goteo": (tr("Consumo de riego por goteo"), tr("m³"), 1, 200),
}
ESQUEMAS = {
    "ajuste_agua_desastres": {
        "titulo": tr("Agua de riego y desastres agrarios"),
        "campos": _campos(agua_desastres.AJ, _NUM),
    }
}
SECCIONES = [("agua_desastres", tr("Agua y desastres"), "ajuste_agua_desastres")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
