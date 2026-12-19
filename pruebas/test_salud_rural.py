"""Pruebas unitarias de salud_rural (riesgos laborales, vacunas, interacciones y retirada)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import salud_rural
from juego.estado_salud_rural import EstadoSaludRural


def _partida_falsa(dinero=200, salud=90):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(salud_rural=EstadoSaludRural(), dinero=dinero, salud=salud)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(salud_rural=True),
        decir=lambda msg: mensajes.append(msg),
        avanzar_horas=lambda h: None,
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_riesgo_tratamiento_y_vacuna():
    p, _, _ = _partida_falsa()
    assert salud_rural.contraer_riesgo(p, "insolacion") is True
    assert p.j.salud_rural.riesgo_activo == "insolacion"
    assert salud_rural.tratar_riesgo(p) is True
    assert p.j.salud_rural.riesgo_activo == ""

    assert salud_rural.vacunar(p, "mordedura_tetanos") is True
    assert salud_rural.contraer_riesgo(p, "mordedura_tetanos") is False


def test_interacciones_retirada_y_servicios():
    p, _, ingresos = _partida_falsa()
    assert salud_rural.comprobar_medicacion(p, "antibiotico", "antiviral") is False
    assert salud_rural.comprobar_medicacion(p, "paracetamol", "", caducado=True) is False
    assert salud_rural.comprobar_medicacion(p, "paracetamol", "") is True

    salud_rural.iniciar_retirada_vet(p, 5)
    assert salud_rural.comprobar_retirada_vet(p) is False
    salud_rural.iniciar_retirada_vet(p, 0)
    assert salud_rural.comprobar_retirada_vet(p) is True

    assert salud_rural.ronda_sanitaria(p) > 0
    assert salud_rural.campana_salud(p) > 0
    assert len(ingresos) == 2
