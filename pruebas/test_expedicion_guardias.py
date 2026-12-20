"""Pruebas unitarias de expedicion_guardias (encuentros, debilidades, fases de jefe, botín y retirada)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_guardias
from juego.estado_expedicion_guardias import EstadoExpedicionGuardias


class AzarAlto:
    def randint(self, a, b):
        return b


class AzarBajo:
    def randint(self, a, b):
        return a


class AzarMedio:
    def randint(self, a, b):
        return 90


def _partida_falsa(salud=100):
    mensajes = []
    j = SimpleNamespace(expedicion_guardias=EstadoExpedicionGuardias(), salud=salud,
                        expedicion=SimpleNamespace(botin_pendiente=[]))
    p = SimpleNamespace(
        j=j,
        cfg={'expedicion_guardias': True},
        decir=lambda msg, *a: mensajes.append(msg),
        sis=SimpleNamespace(),
    )
    return p, mensajes


def test_jefe_fases_debilidad_contraataque_botin_y_retirada():
    p, mensajes = _partida_falsa()
    assert expedicion_guardias.iniciar_encuentro(p, "jefe", profundidad=2, azar=AzarAlto()) is True
    assert p.j.expedicion_guardias.jefe_vida == 100
    assert p.j.expedicion_guardias.jefe_fase == 1
    assert expedicion_guardias.atacar_encuentro(p, "luz") == []
    assert p.j.expedicion_guardias.jefe_fase == 2
    assert p.j.salud == 90  # contraataque 17 * 1,25 / 2 por debilidad
    assert expedicion_guardias.atacar_encuentro(p, "luz") == []
    assert p.j.expedicion_guardias.jefe_fase == 3
    assert p.j.salud == 77
    botin = expedicion_guardias.atacar_encuentro(p, "luz")
    assert "reliquia_mayor" in botin
    assert p.j.expedicion_guardias.derrotados == 1
    assert p.j.expedicion_guardias.guardias_derrotados == ["jefe"]
    assert "reliquia_mayor" in p.j.expedicion.botin_pendiente
    assert p.j.salud == 77  # al vencer no hay contraataque
    assert any("botín" in m for m in mensajes)

    assert expedicion_guardias.iniciar_encuentro(p, "enjambre", profundidad=1) is True
    assert expedicion_guardias.retirarse_encuentro(p) is True
    assert p.j.salud == 69
    assert p.j.expedicion_guardias.retiradas == 1
    assert contenido.SISTEMAS.get("expedicion_guardias") == "delitos"


def test_debilidad_reduce_dano_y_probabilidad_de_botin():
    p, _ = _partida_falsa()
    assert expedicion_guardias.iniciar_encuentro(p, "guardian", profundidad=1) is True
    # ataque normal: sin bonus y con contraataque completo (10)
    assert expedicion_guardias.atacar_encuentro(p, "") == []
    assert p.j.salud == 90
    # probabilidad 80 del emblema: con tirada baja no cae; con alta sí
    p2, _ = _partida_falsa()
    expedicion_guardias.iniciar_encuentro(p2, "guardian", profundidad=1)
    # guardian 70 de vida: dos golpes con luz (35) lo derrotan
    botin = []
    for _ in range(2):
        botin = expedicion_guardias.atacar_encuentro(p2, "luz", azar=AzarMedio())
    assert botin == []
    p3, _ = _partida_falsa()
    expedicion_guardias.iniciar_encuentro(p3, "guardian", profundidad=1)
    for _ in range(2):
        botin = expedicion_guardias.atacar_encuentro(p3, "luz", azar=AzarBajo())
    assert botin == ["emblema_bronce"]


def test_guardia_de_sala_bloquea_registro_y_no_reaparece():
    p, _ = _partida_falsa()
    assert expedicion_guardias.al_entrar_sala(p, "camara_central", profundidad=2) is True
    assert p.j.expedicion_guardias.encuentro_activo == "guardian"
    assert p.j.expedicion_guardias.encuentro_sala == "camara_central"
    assert expedicion_guardias.al_entrar_sala(p, "camara_central", profundidad=2) is False
    assert expedicion_guardias.bloquea_registro(p, "camara_central") is True
    assert expedicion_guardias.bloquea_registro(p, "vestibulo") is False
    ops = expedicion_guardias.opciones_sala(p, "camara_central")
    assert ops and all(o.ayuda for o in ops)
    # guardián de profundidad 2: 70 + 20 = 90 de vida; tres golpes de luz (35) lo derrotan
    for _ in range(3):
        expedicion_guardias.atacar_encuentro(p, "luz", azar=AzarAlto())
    assert p.j.expedicion_guardias.encuentro_activo == ""
    assert "guardian@camara_central" in p.j.expedicion_guardias.guardias_derrotados
    assert expedicion_guardias.al_entrar_sala(p, "camara_central") is False
    assert expedicion_guardias.opciones_sala(p, "camara_central") == []


def test_alerta_por_ruido_de_trampas():
    p, mensajes = _partida_falsa()
    assert expedicion_guardias.al_ruido(p, 30) is False
    assert p.j.expedicion_guardias.alerta == 30
    assert expedicion_guardias.al_ruido(p, 30) is True
    assert p.j.expedicion_guardias.alerta == 0
    assert p.j.expedicion_guardias.encuentro_activo == "patrulla"
    assert any("alerta" in m for m in mensajes)
    # con encuentro activo la alerta se acumula pero no abre otro
    assert expedicion_guardias.al_ruido(p, 80) is False
    assert p.j.expedicion_guardias.alerta == 80


def test_retirada_por_salud_baja_y_evaluacion():
    p, mensajes = _partida_falsa(salud=100)
    expedicion_guardias.iniciar_encuentro(p, "jefe", profundidad=3)
    ev = expedicion_guardias.evaluar_encuentro(p)
    assert ev["activo"] is True and ev["turnos"] >= 1
    assert expedicion_guardias.debe_retirarse(p) is False
    p.j.salud = 25
    assert expedicion_guardias.debe_retirarse(p) is True
    assert expedicion_guardias.evaluar_encuentro(p)["puede_ganar"] is False
    assert expedicion_guardias.retirarse_encuentro(p) is True
    assert p.j.salud == 17
    assert expedicion_guardias.retirarse_encuentro(p) is False
    assert any("encuentro activo" in m for m in mensajes)


def test_perfil_y_botin_personalizados_por_mod():
    expedicion_guardias.configurar({
        "guardias_expedicion": [{"id": "centinela_mod", "nombre": "centinela de prueba", "tipo": "guardian",
                                 "naturaleza": "constructo", "debilidades": ["agua"], "vida_base": 20,
                                 "escala_vida": 0, "dano": 2, "escala_dano": 0, "fases": 1,
                                 "botin": ["pieza_mod"], "sala": "sala_mod", "ayuda": "Perfil de prueba."}],
        "botines_guardia": [{"id": "pieza_mod", "nombre": "Pieza mod", "prob": 100, "valor": 99}],
    })
    try:
        p, _ = _partida_falsa()
        assert expedicion_guardias.al_entrar_sala(p, "sala_mod") is True
        botin = expedicion_guardias.atacar_encuentro(p, "agua")
        assert botin == ["pieza_mod"]
    finally:
        expedicion_guardias.configurar({"guardias_expedicion": [], "botines_guardia": []})


def test_menu_guardias_opciones_y_lugar():
    p, _ = _partida_falsa()
    abiertos = []

    class App:
        def abrir(self, m):
            abiertos.append(m)

        def cerrar(self, m):
            pass

    p.app = App()
    m = expedicion_guardias.menu_guardias(p)
    assert m is not None and all(o.ayuda for o in m.opciones)
    assert any("Enfrentarse a" in o.texto for o in m.opciones)
    assert expedicion_guardias.opciones_expedicion(p) == []
    expedicion_guardias.iniciar_encuentro(p, "jefe", 2)
    m2 = expedicion_guardias.menu_guardias(p)
    assert any("debilidad" in o.texto for o in m2.opciones)
    assert any("Retirarse" in o.texto for o in m2.opciones)
    assert expedicion_guardias.opciones_expedicion(p)
    sub = expedicion_guardias.ExpedicionGuardias(p)
    assert sub.opciones_lugar(SimpleNamespace(id="cementerio", tipo="monumento"))
    assert sub.opciones_sala("camara_central")  # encuentro activo: opciones de combate