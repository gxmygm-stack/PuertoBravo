"""Pruebas unitarias de expedicion_equipo (roles, carga, moral, raciones, órdenes y reparto)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_equipo
from juego.estado_expedicion_equipo import EstadoExpedicionEquipo


def _partida_falsa(dinero=400):
    mensajes = []
    j = SimpleNamespace(expedicion_equipo=EstadoExpedicionEquipo(), dinero=dinero)
    p = SimpleNamespace(
        j=j,
        cfg=SimpleNamespace(expedicion_equipo=True),
        decir=lambda msg: mensajes.append(msg),
    )
    return p, mensajes


def test_reclutamiento_carga_ordenes_y_raciones():
    p, _ = _partida_falsa()
    assert expedicion_equipo.reclutar_miembro(p, "Eva", "reconocimiento", 10) is True
    assert expedicion_equipo.reclutar_miembro(p, "Leo", "carga", 15) is True
    assert expedicion_equipo.capacidad_carga(p) == 70
    assert expedicion_equipo.cargar_peso(p, 50) is True
    assert expedicion_equipo.cargar_peso(p, 30) is False
    assert expedicion_equipo.dar_orden(p, "explorar") is True
    assert expedicion_equipo.reparto_neto(p, 1000) == 750

    p.j.expedicion_equipo.raciones = 0
    assert expedicion_equipo.consumir_racion(p) is False
    assert p.j.expedicion_equipo.moral_media == 70
    assert contenido.SISTEMAS.get("expedicion_equipo") == "delitos"


def test_rol_y_orden_personalizados_por_mod():
    p, _ = _partida_falsa()
    assert expedicion_equipo.reclutar_miembro(p, "Sora", "cartografia_mod", 5) is True
    assert expedicion_equipo.dar_orden(p, "vigilar_mod") is True
