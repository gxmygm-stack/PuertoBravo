"""Esquema del editor para cadena de frío, inspección y certificaciones (certificacion_frio.py)."""
from juego.i18n import tr
from juego import certificacion_frio
from .esquema_ganaderia import _campos

_NUM = {
    "precio_transporte_frio": (tr("Precio del transporte refrigerado"), tr("Euros"), 0, 10000),
    "precio_inspeccion": (tr("Precio de la inspección sanitaria"), tr("Euros"), 0, 1000),
    "precio_cert_organica": (tr("Precio de la certificación orgánica"), tr("Euros"), 0, 5000),
    "precio_do": (tr("Precio de la denominación de origen"), tr("Euros"), 0, 5000),
    "merma_sin_frio_pct": (tr("Merma de transporte sin frío (%)"), tr("Porcentaje"), 0, 100),
    "merma_con_frio_pct": (tr("Merma de transporte con frío (%)"), tr("Porcentaje"), 0, 100),
    "prima_lote_certificado": (tr("Prima legal por lote certificado"), tr("Euros"), 0, 2000),
}
ESQUEMAS = {
    "ajuste_certificacion_frio": {
        "titulo": tr("Cadena de frío y certificaciones"),
        "campos": _campos(certificacion_frio.AJ, _NUM),
    }
}
SECCIONES = [("certificacion_frio", tr("Frío y certificación"), "ajuste_certificacion_frio")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
