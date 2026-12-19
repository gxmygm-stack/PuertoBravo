"""Pruebas unitarias de expedicion_intel (rumores, mapas, permisos, rivales y ganchos de serie)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_intel
from juego.estado_expedicion_intel import EstadoExpedicionIntel


def _partida_falsa(dinero=400):
    mensajes = []
    j = SimpleNamespace(expedicion_intel=EstadoExpedicionIntel(), dinero=dinero)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(expedicion_intel=True),
        decir=lambda msg: mensajes.append(msg),
    )
    return p, mensajes


def test_rumores_mapas_permiso_rival_y_serie():
    p, _ = _partida_falsa()
    assert expedicion_intel.registrar_rumor(p, "galería sellada") == 1
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is False
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is False
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is True
    assert "cripta_sur" in p.j.expedicion_intel.sitios_descubiertos

    assert expedicion_intel.comprar_permiso_arqueo(p) is True
    assert expedicion_intel.avanzar_rival(p) == 15
    expedicion_intel.ajustar_faccion(p, "coleccionistas", 25)
    res = expedicion_intel.gancho_capitulo(p, True)
    assert res["capitulo"] == 2
    assert res["faccion_dominante"] == "coleccionistas"
    assert contenido.SISTEMAS.get("expedicion_intel") == "delitos"


def test_faccion_arbitraria_definida_por_mod():
    p, _ = _partida_falsa()
    assert expedicion_intel.ajustar_faccion(p, "gremio_personalizado_mod", 40) is True
    res = expedicion_intel.gancho_capitulo(p, False)
    assert res["faccion_dominante"] == "gremio_personalizado_mod"
