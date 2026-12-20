"""Esquema del editor para inventario común (inventario_comun.py)."""
from juego.i18n import tr
from juego import inventario_comun
from .esquema_ganaderia import _campos, c

_NUM = {
    "peso_max_defecto": (tr("Peso máximo por defecto de un contenedor"), tr("Kilos"), 1, 10000),
}
ESQUEMAS = {
    "ajuste_inventario_comun": {
        "titulo": tr("Inventario común y contenedores"),
        "campos": _campos(inventario_comun.AJ, _NUM),
    },
    "articulo_inventario": {
        "titulo": tr("Artículo de inventario común"),
        "campos": [
            c("id", tr("Identificador"), "texto", tr("Identificador único del artículo.")),
            c("nombre", tr("Nombre"), "texto", tr("Nombre visible del artículo.")),
            c("efectos", tr("Efectos"), "texto", tr("Diccionario atributo -> delta numérico.")),
        ],
    },
}
SECCIONES = [
    ("inventario_comun", tr("Inventario común"), "ajuste_inventario_comun"),
    ("articulos_inventario", tr("Artículos de inventario"), "articulo_inventario"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
