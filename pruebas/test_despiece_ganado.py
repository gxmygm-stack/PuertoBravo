"""Pruebas unitarias de despiece_ganado (cortes, sebo, jabón, biogás y forrajes)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import despiece_ganado
from juego.estado_despiece_ganado import EstadoDespieceGanado


def _partida_falsa(carne=20, estiercol=30):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(
        despiece_ganado=EstadoDespieceGanado(),
        ganaderia=SimpleNamespace(carne=carne, estiercol=estiercol),
        dinero=0,
    )
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(despiece_ganado=True),
        decir=lambda msg: mensajes.append(msg),
        avanzar_horas=lambda h: None,
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_despiece_jabon_biogas_y_venta():
    p, mensajes, ingresos = _partida_falsa(carne=15, estiercol=20)
    assert despiece_ganado.despiezar_carne(p, 10) is True
    assert p.j.ganaderia.carne == 5
    assert p.j.despiece_ganado.sebo >= 1
    assert p.j.despiece_ganado.cortes.get("solomillo", 0) >= 1

    assert despiece_ganado.elaborar_jabon_sebo(p, 1) is True
    assert p.j.despiece_ganado.jabon_sebo == 2

    assert despiece_ganado.producir_biogas(p, 2) is True
    assert p.j.ganaderia.estiercol == 0
    assert p.j.despiece_ganado.biogas == 2

    assert despiece_ganado.preparar_forraje(p, "heno", 3) is True
    assert despiece_ganado.preparar_forraje(p, "ensilaje", 2) is True
    assert p.j.despiece_ganado.heno == 3
    assert p.j.despiece_ganado.ensilaje == 2

    total = despiece_ganado.vender_todo(p)
    assert total > 0
    assert p.j.dinero == total
    assert ingresos and ingresos[0][1] == "despiece_ganado"
    assert mensajes


def test_limites_sin_materia_prima():
    p, _, _ = _partida_falsa(carne=0, estiercol=0)
    assert despiece_ganado.despiezar_carne(p, 5) is False
    assert despiece_ganado.elaborar_jabon_sebo(p, 1) is False
    assert despiece_ganado.producir_biogas(p, 1) is False
    assert despiece_ganado.vender_todo(p) == 0
