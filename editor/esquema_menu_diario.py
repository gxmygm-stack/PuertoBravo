"""Esquema del editor para el menú diario del restaurante (menu_diario.py)."""
from juego.i18n import tr
from juego import menu_diario
from .esquema_ganaderia import _campos, _HORAS, _PCT

_NUM = {
    "raciones_dia": (tr("Raciones del menú que se pueden servir al día"), tr("Entero"), 1, 100),
    "platos_dia": (tr("Platos distintos que ofrece el menú cada día"), tr("Entero"), 1, 20),
    "recargo_pct": (tr("Porcentaje extra que paga el restaurante"), _PCT, 0, 300),
    "servir_horas": (tr("Horas que lleva servir una tanda"), _HORAS, 0, 24),
}
ESQUEMAS = {"ajuste_menu_diario": {"titulo": tr("Menú diario: números y frases"), "campos": _campos(menu_diario.AJ, _NUM)}}
SECCIONES = [("menu_diario", tr("Menú diario del restaurante"), "ajuste_menu_diario")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
