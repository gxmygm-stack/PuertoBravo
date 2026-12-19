"""Pruebas unitarias de certificacion_frio (cadena de frío, inspección, sello orgánico y trazabilidad)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import certificacion_frio
from juego.estado_certificacion_frio import EstadoCertificacionFrio


def _partida_falsa(dinero=1500):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(certificacion_frio=EstadoCertificacionFrio(), dinero=dinero)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(certificacion_frio=True),
        decir=lambda msg: mensajes.append(msg),
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_frio_inspeccion_certificacion_y_lote():
    p, _, ingresos = _partida_falsa()
    assert certificacion_frio.emitir_lote_trazable(p, "queso") == ""
    assert certificacion_frio.calcular_merma(p, 100) == 18
    assert certificacion_frio.activar_transporte_frio(p) is True
    assert certificacion_frio.calcular_merma(p, 100) == 3

    assert certificacion_frio.pasar_inspeccion(p) is True
    assert certificacion_frio.certificar_organico(p) is True
    assert certificacion_frio.certificar_origen(p) is True
    codigo = certificacion_frio.emitir_lote_trazable(p, "queso")
    assert codigo == "PB-0001"
    assert ingresos and ingresos[0][1] == "certificacion_frio"
