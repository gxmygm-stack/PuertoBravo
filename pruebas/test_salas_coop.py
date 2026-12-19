"""Pruebas unitarias de servidor/salas_coop.py (salas 2-4 jugadores y tablón de encargos)."""
import os

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from servidor.salas_coop import GestorSalasCoop


def test_salas_coop_y_reparto():
    g = GestorSalasCoop(max_por_sala=3)
    sid = g.crear_sala("ana", "expedicion", max_jugadores=2)
    assert g.unirse(sid, "luis") is True
    assert g.unirse(sid, "marta") is False  # capacidad llena
    assert g.todos_listos(sid) is False
    g.marcar_listo(sid, "ana", True)
    g.marcar_listo(sid, "luis", True)
    assert g.todos_listos(sid) is True
    assert g.actualizar_estado(sid, "sala", "camara_central") is True
    reparto = g.repartir_botin(sid, 101)
    assert reparto == {"ana": 51, "luis": 50}


def test_tablon_encargos_entre_jugadores():
    g = GestorSalasCoop()
    eid = g.publicar_encargo("ana", "Entrega urgente", 150)
    assert g.aceptar_encargo(eid, "ana") is False
    assert g.aceptar_encargo(eid, "luis") is True
    assert g.completar_encargo(eid, "otro") == 0
    assert g.completar_encargo(eid, "luis") == 150
