"""Pruebas unitarias de mundo_eventos_facciones (fases de evento y propagación entre facciones)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import mundo_eventos_facciones as mef
from juego.estado_mundo_eventos_facciones import EstadoMundoEventosFacciones


def test_evento_multifase_y_propagacion_facciones():
    j = SimpleNamespace(mundo_eventos_facciones=EstadoMundoEventosFacciones())
    p = SimpleNamespace(j=j, cfg=SimpleNamespace(mundo_eventos_facciones=True))

    assert mef.iniciar_evento(p, "tormenta_mod", ["aviso", "impacto", "recuperacion"]) is True
    assert mef.avanzar_evento(p, "tormenta_mod") == "impacto"
    assert mef.avanzar_evento(p, "tormenta_mod") == "recuperacion"
    assert mef.avanzar_evento(p, "tormenta_mod") == "recuperacion"
    assert j.mundo_eventos_facciones.eventos_activos["tormenta_mod"]["cerrado"] is True

    mef.configurar_relaciones_facciones({"faccion_a": {"aliados": ["faccion_b"], "rivales": ["faccion_c"]}})
    assert mef.ajustar_reputacion(p, "faccion_a", 20) == 20
    assert j.mundo_eventos_facciones.reputacion["faccion_b"] == 10
    assert j.mundo_eventos_facciones.reputacion["faccion_c"] == -10


def test_deduplicacion_y_eventos_abiertos():
    j = SimpleNamespace(mundo_eventos_facciones=EstadoMundoEventosFacciones())
    p = SimpleNamespace(j=j, cfg=SimpleNamespace(mundo_eventos_facciones=True))
    mef.configurar_relaciones_facciones({"fa": {"aliados": ["fb", "fb"], "rivales": ["fc", "fc"]}})
    mef.ajustar_reputacion(p, "fa", 10)
    assert j.mundo_eventos_facciones.reputacion["fb"] == 5
    assert j.mundo_eventos_facciones.reputacion["fc"] == -5
    mef.iniciar_evento(p, "ev_vivo")
    assert "ev_vivo" in mef.eventos_activos_abiertos(p)
