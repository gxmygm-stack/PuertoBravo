"""Pruebas unitarias de expedicion_guardias (encuentros, debilidades, fases de jefe y retirada)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_guardias
from juego.estado_expedicion_guardias import EstadoExpedicionGuardias


def _partida_falsa():
    mensajes = []
    j = SimpleNamespace(expedicion_guardias=EstadoExpedicionGuardias(), salud=100)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(expedicion_guardias=True),
        decir=lambda msg: mensajes.append(msg),
    )
    return p, mensajes


def test_jefe_fases_debilidad_botin_y_retirada():
    p, _ = _partida_falsa()
    assert expedicion_guardias.iniciar_encuentro(p, "jefe", profundidad=2) is True
    assert p.j.expedicion_guardias.jefe_vida == 100
    assert expedicion_guardias.atacar_encuentro(p, "luz") == []
    assert expedicion_guardias.atacar_encuentro(p, "luz") == []
    assert p.j.expedicion_guardias.jefe_fase == 2
    botin = expedicion_guardias.atacar_encuentro(p, "luz")
    assert "reliquia_mayor" in botin
    assert p.j.expedicion_guardias.derrotados == 1

    assert expedicion_guardias.iniciar_encuentro(p, "enjambre", profundidad=1) is True
    assert expedicion_guardias.retirarse_encuentro(p) is True
    assert p.j.salud < 100
    assert contenido.SISTEMAS.get("expedicion_guardias") == "delitos"


def test_perfil_guardia_personalizado_por_mod():
    expedicion_guardias.registrar_perfiles([{"id": "centinela_mod", "nombre": "centinela de prueba", "debilidad": "agua", "botin": ["pieza_mod"]}])
    p, _ = _partida_falsa()
    assert expedicion_guardias.iniciar_encuentro(p, "centinela_mod", 1) is True
