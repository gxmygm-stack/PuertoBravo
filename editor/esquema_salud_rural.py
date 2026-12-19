"""Esquema del editor para salud rural, vacunación y control veterinario (salud_rural.py)."""
from juego.i18n import tr
from juego import salud_rural
from .esquema_ganaderia import _campos, _HORAS

_NUM = {
    "precio_tratamiento": (tr("Precio de tratar un riesgo rural"), tr("Euros"), 0, 500),
    "precio_vacuna": (tr("Precio de la vacuna preventiva"), tr("Euros"), 0, 500),
    "vacuna_duracion_dias": (tr("Días de protección de la vacuna"), tr("Días"), 1, 365),
    "pago_ronda_sanitaria": (tr("Pago por ronda sanitaria rural"), tr("Euros"), 0, 1000),
    "pago_campana_salud": (tr("Pago por campaña de salud pública"), tr("Euros"), 0, 1000),
    "retirada_vet_defecto": (tr("Días de retirada veterinaria por defecto"), tr("Días"), 0, 60),
    "dano_riesgo": (tr("Salud que resta un riesgo rural"), tr("Puntos"), 0, 100),
    "horas_ronda": (tr("Horas de una ronda sanitaria"), _HORAS, 0, 12),
    "horas_campana": (tr("Horas de una campaña de salud"), _HORAS, 0, 12),
}
ESQUEMAS = {
    "ajuste_salud_rural": {
        "titulo": tr("Salud rural y control veterinario"),
        "campos": _campos(salud_rural.AJ, _NUM),
    }
}
SECCIONES = [("salud_rural", tr("Salud rural"), "ajuste_salud_rural")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "salud"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
