"""Pruebas del motor de exploración subterránea por nodos (expedicion.py)."""
from types import SimpleNamespace
from juego import choques_mods, contenido, expedicion
from juego.estado_expedicion import EstadoExpedicion


def _partida_falsa():
    mensajes, ingresos = [], []
    j = SimpleNamespace(expedicion=EstadoExpedicion(), dinero=0, calor=0)
    p = SimpleNamespace(
        j=j,
        cfg={"expedicion": True},
        decir=lambda msg, *a: mensajes.append(msg),
        pasar_horas=lambda h: None,
        dar_dinero=lambda n: setattr(j, "dinero", j.dinero + n),
    )
    return p, mensajes, ingresos


def test_flujo_completo_de_salas_atajo_y_extraccion():
    p, _, _ = _partida_falsa()
    assert expedicion.entrar_sitio(p, "camara_norte") is True
    assert p.j.expedicion.sala_actual == "vestibulo"
    assert expedicion.mover_a_sala(p, "camara_central") is False
    assert expedicion.mover_a_sala(p, "pozo") is True
    assert expedicion.registrar_sala(p) == []
    assert "pozo" in p.j.expedicion.progreso_sitios["camara_norte"]["atajos"]
    assert expedicion.mover_a_sala(p, "camara_central") is True
    botin = expedicion.registrar_sala(p)
    assert len(botin) == 2
    assert expedicion.estado_sala(p, "camara_norte", "camara_central") == "saqueada"
    total = expedicion.extraer_y_liquidar(p)
    assert total > 0 and p.j.dinero == total
    assert expedicion.reiniciar_sitio(p, "camara_norte") is True
    assert expedicion.estado_sala(p, "camara_norte", "camara_central") == "nueva"


def test_derrumbe_capacidad_y_choques():
    p, _, _ = _partida_falsa()
    expedicion.entrar_sitio(p, "camara_norte")
    expedicion.derrumbar_sala(p, "galeria")
    assert expedicion.mover_a_sala(p, "galeria") is False
    assert contenido.SISTEMAS.get("expedicion") == "delitos"
    assert {"sitios_expedicion", "reliquias", "trampas", "tablas_botin", "equipos_expedicion"}.issubset(choques_mods.CONTENIDO)


def test_sitio_personalizado_por_mod():
    expedicion.registrar_sitios([{
        "id": "galeria_mod", "nombre": "Galería de prueba", "profundidad": 1, "entrada": "inicio",
        "salas": {"inicio": {"nombre": "Inicio", "piso": 0, "conexiones": [], "salida": True, "botin": ["muestra_mod"]}},
    }])
    p, _, _ = _partida_falsa()
    assert expedicion.entrar_sitio(p, "galeria_mod") is True
    assert expedicion.registrar_sala(p) == ["muestra_mod"]


def test_subsistema_y_menu_ayuda():
    p, _, _ = _partida_falsa()
    sub = expedicion.Expedicion(p)

    assert sub.si() is True
    p.j.expedicion.progreso_sitios = {}
    # las opciones del lugar exigen local con id y tipo permitido
    l = SimpleNamespace(id="cementerio", tipo="cementerio")
    ops = sub.opciones_lugar(l)
    assert len(ops) == 1 and ops[0].ayuda
    p.cfg["expedicion"] = False
    assert sub.si() is False and sub.opciones_lugar(l) == []

