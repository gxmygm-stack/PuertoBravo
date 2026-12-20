"""Esquema del editor para el ciclo de vida de reliquias (expedicion_reliquias.py)."""
from juego.i18n import tr
from juego import expedicion_reliquias
from .esquema_ganaderia import _campos

_NUM = {
    "precio_tasacion": (tr("Precio de tasar una reliquia"), tr("Euros"), 0, 500),
    "precio_restaurar": (tr("Precio de restaurar una reliquia"), tr("Euros"), 0, 1000),
    "valor_base_comun": (tr("Valor base de reliquia común"), tr("Euros"), 1, 5000),
    "valor_base_rara": (tr("Valor base de reliquia rara"), tr("Euros"), 1, 20000),
    "bonus_autentica_pct": (tr("Bonificación por autenticidad (%)"), tr("Porcentaje"), 0, 200),
    "prestigio_donacion": (tr("Prestigio al donar al museo"), tr("Puntos"), 0, 50),
    "calor_mercado_negro": (tr("Calor policial por venta irregular"), tr("Puntos"), 0, 100),
}
ESQUEMAS = {
    "ajuste_expedicion_reliquias": {
        "titulo": tr("Reliquias: tasación, restauración y circulación"),
        "campos": _campos(expedicion_reliquias.AJ, _NUM),
    }
}
SECCIONES = [("expedicion_reliquias", tr("Reliquias"), "ajuste_expedicion_reliquias")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
