"""Esquema del editor para el registro unificado de productos (registro_productos.py)."""
from juego.i18n import tr
from juego import registro_productos
from .esquema_ganaderia import _campos

_NUM = {
    "max_lotes": (tr("Lotes máximos que enseña el registro"), tr("Entero"), 1, 500),
    "calidad_buena_pct": (tr("Porcentaje de lotes de calidad buena"), tr("Por ciento"), 0, 100),
    "calidad_excelente_pct": (tr("Porcentaje de lotes de calidad excelente"), tr("Por ciento"), 0, 100),
}

ESQUEMAS = {
    "ajuste_registro_productos": {"titulo": tr("Registro de productos: números y frases"),
                                  "campos": _campos(registro_productos.AJ, _NUM)},
}
SECCIONES = [("registro_productos", tr("Registro unificado de productos"), "ajuste_registro_productos")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
