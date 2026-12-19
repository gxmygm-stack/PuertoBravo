"""Pruebas unitarias de expedicion_trampas (trampas, mecanismos, equipo y exposición)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_trampas
from juego.estado_expedicion_trampas import EstadoExpedicionTrampas


def _partida_falsa():
    mensajes = []
    j = SimpleNamespace(expedicion_trampas=EstadoExpedicionTrampas(), salud=100)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(expedicion_trampas=True),
        decir=lambda msg: mensajes.append(msg),
    )
    return p, mensajes


def test_trampas_mecanismos_luz_y_exposicion():
    p, _ = _partida_falsa()
    assert expedicion_trampas.consumir_luz(p) is True
    assert p.j.expedicion_trampas.luz_bateria == 90

    assert expedicion_trampas.desarmar_trampa(p, "t1", True) is True
    assert "t1" in p.j.expedicion_trampas.trampas_desarmadas
    assert expedicion_trampas.desarmar_trampa(p, "t2", False) is False
    assert p.j.salud < 100 and p.j.expedicion_trampas.ruido > 0

    assert expedicion_trampas.resolver_mecanismo(p, "m1", "dial", True) is True
    assert "m1" in p.j.expedicion_trampas.mecanismos_resueltos

    # máscara protege frente a gas_toxico mientras queden filtros
    assert expedicion_trampas.aplicar_exposicion(p, "gas_toxico") is False
    p.j.expedicion_trampas.mascara_filtro = 0
    assert expedicion_trampas.aplicar_exposicion(p, "gas_toxico") is True
    assert p.j.expedicion_trampas.exposicion == "gas_toxico"

    assert expedicion_trampas.recargar_equipo(p) is True
    assert p.j.expedicion_trampas.mascara_filtro == 3
    assert contenido.SISTEMAS.get("expedicion_trampas") == "delitos"


def test_mecanismo_y_exposicion_personalizados_por_mod():
    p, _ = _partida_falsa()
    assert expedicion_trampas.resolver_mecanismo(p, "m_mod", "contrapeso_mod", True) is True
    assert expedicion_trampas.aplicar_exposicion(p, "esporas_mod") is True
