"""Pruebas unitarias de expedicion_reliquias (ciclo completo de tasación, restauración, museo y venta)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_reliquias
from juego.estado_expedicion_reliquias import EstadoExpedicionReliquias


def _partida_falsa(dinero=300):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(expedicion_reliquias=EstadoExpedicionReliquias(), dinero=dinero, prestigio=0, calor=0)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(expedicion_reliquias=True),
        decir=lambda msg: mensajes.append(msg),
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_ciclo_completo_de_reliquias():
    p, _, ingresos = _partida_falsa()
    expedicion_reliquias.registrar_reliquia(p, "r1", rareza="rara", integridad=50, autentica=True, legal=False)
    expedicion_reliquias.registrar_reliquia(p, "r2", rareza="comun", integridad=80, autentica=True, legal=True)
    expedicion_reliquias.registrar_reliquia(p, "r3", rareza="comun", integridad=70, autentica=False, legal=False)

    assert expedicion_reliquias.tasar_reliquia(p, "r1") > 0
    assert expedicion_reliquias.restaurar_reliquia(p, "r1") is True
    assert expedicion_reliquias.vender_reliquia(p, "r1", "subasta") == 0  # ilegal no entra a subasta
    assert expedicion_reliquias.vender_reliquia(p, "r1", "mercado_negro") > 0
    assert expedicion_reliquias.vender_reliquia(p, "r2", "subasta") > 0
    assert expedicion_reliquias.donar_al_museo(p, "r3") is True
    assert p.j.prestigio > 0
    assert ingresos[0][1] == "bajos_fondos"
    assert ingresos[1][1] == "oficios"
    assert contenido.SISTEMAS.get("expedicion_reliquias") == "delitos"


def test_rareza_y_canal_personalizados_por_mod():
    p, _, _ = _partida_falsa()
    it = expedicion_reliquias.registrar_reliquia(p, "rmod", rareza="unica_mod", legal=True)
    assert it["rareza"] == "unica_mod"
    assert expedicion_reliquias.vender_reliquia(p, "rmod", "coleccionista_mod") > 0
