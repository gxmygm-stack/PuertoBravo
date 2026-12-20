"""Pruebas unitarias de mundo_eventos_facciones (fases de evento y propagación entre facciones)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import mundo_eventos_facciones as mef
from juego.estado_mundo_eventos_facciones import EstadoMundoEventosFacciones


def test_evento_multifase_y_propagacion_facciones():
    j = SimpleNamespace(mundo_eventos_facciones=EstadoMundoEventosFacciones())
    p = SimpleNamespace(j=j, cfg={"mundo_eventos_facciones": True}, sis=SimpleNamespace())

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
    p = SimpleNamespace(j=j, cfg={"mundo_eventos_facciones": True}, sis=SimpleNamespace())
    mef.configurar_relaciones_facciones({"fa": {"aliados": ["fb", "fb"], "rivales": ["fc", "fc"]}})
    mef.ajustar_reputacion(p, "fa", 10)
    assert j.mundo_eventos_facciones.reputacion["fb"] == 5
    assert j.mundo_eventos_facciones.reputacion["fc"] == -5
    mef.iniciar_evento(p, "ev_vivo")
    assert "ev_vivo" in mef.eventos_activos_abiertos(p)


def test_configurar_y_avance_diario_conectado():
    mef.configurar({"relaciones_facciones": [
        {"id": "gremio", "aliados": ["pueblo"], "rivales": ["banda_x"]},
    ]})
    assert "gremio" in mef._RELACIONES
    mensajes = []
    j = SimpleNamespace(mundo_eventos_facciones=EstadoMundoEventosFacciones())
    p = SimpleNamespace(j=j, cfg={"mundo_eventos_facciones": True}, sis=SimpleNamespace(),
                        decir=lambda m: mensajes.append(m))
    sis = mef.MundoEventosFacciones(p)
    eventos = []

    class Bus:
        def escuchar(self, nombre, fn):
            eventos.append((nombre, fn))

    sis.conectar(Bus())
    assert eventos and eventos[0][0] == "dia_nuevo"
    mef.iniciar_evento(p, "sequia_mod", ["aviso", "sequia"])
    eventos[0][1](3)
    assert j.mundo_eventos_facciones.eventos_activos["sequia_mod"]["fase"] == "sequia"
    assert any("sequia_mod" in m for m in mensajes)
    assert sis.si() is True and sis.activo() is True