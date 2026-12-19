"""Pruebas unitarias de vida_rural_extra (lotes, sobras/compost, dieta, agroturismo, banda ancha e incidentes)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import vida_rural_extra
from juego.estado_vida_rural_extra import EstadoVidaRuralExtra


def _partida_falsa(en_linea=False, dinero=500):
    mensajes = []
    ingresos = []
    j = SimpleNamespace(vida_rural_extra=EstadoVidaRuralExtra(), dinero=dinero, calor=0)
    p = SimpleNamespace(
        j=j,
        en_linea=en_linea,
        cfg=SimpleNamespace(vida_rural_extra=True),
        decir=lambda msg: mensajes.append(msg),
        avanzar_horas=lambda h: None,
        ingresar=lambda cant, desc, origen: (ingresos.append((cant, origen)), setattr(j, "dinero", j.dinero + cant)),
    )
    return p, mensajes, ingresos


def test_lotes_compost_dieta_agroturismo_y_banda_ancha():
    p, _, ingresos = _partida_falsa()
    assert vida_rural_extra.preparar_lote_comida(p, 4) == 4
    assert vida_rural_extra.reciclar_sobras_compost(p) == 1
    assert vida_rural_extra.registrar_dieta(p, "pesada") == -5
    assert vida_rural_extra.registrar_dieta(p, "equilibrada") == 8
    assert vida_rural_extra.organizar_agroturismo(p) > 0
    assert vida_rural_extra.contratar_banda_ancha(p) is True
    assert ingresos and ingresos[0][1] == "vida_rural_extra"


def test_incidentes_sanitarios_aislados_fuera_de_linea():
    p_online, _, _ = _partida_falsa(en_linea=True)
    assert vida_rural_extra.registrar_incidente_privado(p_online, "medicamento_falso") is False

    p_offline, _, _ = _partida_falsa(en_linea=False)
    for inc in ("medicamento_falso", "vet_deficiente", "abuso_antibiotico", "ocultar_brote"):
        assert vida_rural_extra.registrar_incidente_privado(p_offline, inc) is True
    assert p_offline.j.calor > 0
