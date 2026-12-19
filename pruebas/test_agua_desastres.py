"""Pruebas unitarias de agua_desastres (derecho de agua, goteo, sequía, helada, granizo y seguro)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import agua_desastres
from juego.estado_agua_desastres import EstadoAguaDesastres


def _partida_falsa(dinero=1500):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(agua_desastres=EstadoAguaDesastres(), dinero=dinero)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(agua_desastres=True),
        decir=lambda msg: mensajes.append(msg),
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_riego_protecciones_y_seguro():
    p, _, ingresos = _partida_falsa()
    assert agua_desastres.regar(p) is True
    assert p.j.agua_desastres.agua_disponible == 75
    assert agua_desastres.ampliar_derecho_agua(p) is True
    assert p.j.agua_desastres.derecho_agua == 150

    assert agua_desastres.instalar_goteo(p) is True
    assert agua_desastres.instalar_malla_granizo(p) is True
    assert agua_desastres.instalar_proteccion_helada(p) is True
    assert agua_desastres.contratar_seguro(p) is True

    dano_granizo = agua_desastres.aplicar_desastre(p, "granizo")
    assert 0 < dano_granizo < 50
    pago = agua_desastres.reclamar_seguro(p)
    assert pago > 0
    assert ingresos and ingresos[0][1] == "agua_desastres"


def test_sin_seguro_no_indemniza():
    p, _, _ = _partida_falsa()
    assert agua_desastres.aplicar_desastre(p, "sequia") == 35
    assert agua_desastres.reclamar_seguro(p) == 0
