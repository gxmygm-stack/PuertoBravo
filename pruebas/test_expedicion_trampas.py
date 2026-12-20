"""Pruebas unitarias de expedicion_trampas (trampas, mecanismos, equipo y exposición)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_trampas
from juego.estado_expedicion_trampas import EstadoExpedicionTrampas


def _partida_falsa(puede_pagar=True):
    mensajes, pagos = [], []
    j = SimpleNamespace(expedicion_trampas=EstadoExpedicionTrampas(), salud=100)
    def pagar(n):
        pagos.append(n)
        return puede_pagar
    p = SimpleNamespace(
        j=j,
        cfg={"expedicion_trampas": True},
        sis=SimpleNamespace(),
        decir=lambda msg, *a: mensajes.append(msg),
        pagar=pagar,
        nivel=lambda hab: 0,
    )
    return p, mensajes, pagos


class AzarAlto:
    def randint(self, a, b):
        return b


class AzarBajo:
    def randint(self, a, b):
        return a


def test_trampas_mecanismos_luz_y_exposicion():
    p, _, pagos = _partida_falsa()
    assert expedicion_trampas.consumir_luz(p) is True
    assert p.j.expedicion_trampas.luz_bateria == 90

    assert expedicion_trampas.desarmar_trampa(p, "losa_pinchos", True) is True
    assert "losa_pinchos" in p.j.expedicion_trampas.trampas_desarmadas
    assert p.j.expedicion_trampas.palanca_dur == 4
    assert expedicion_trampas.desarmar_trampa(p, "dardo_camara", False) is False
    assert p.j.salud < 100 and p.j.expedicion_trampas.ruido > 0
    assert p.j.expedicion_trampas.efectos_pendientes  # veneno diferido

    assert expedicion_trampas.resolver_mecanismo(p, "puerta_galeria", intento="4") is False
    assert "puerta_galeria" not in p.j.expedicion_trampas.mecanismos_resueltos
    assert expedicion_trampas.resolver_mecanismo(p, "puerta_galeria", intento="5") is True
    assert "puerta_galeria" in p.j.expedicion_trampas.mecanismos_resueltos

    # máscara protege frente a gas_toxico mientras queden filtros
    assert expedicion_trampas.aplicar_exposicion(p, "gas_toxico") is False
    p.j.expedicion_trampas.mascara_filtro = 0
    assert expedicion_trampas.aplicar_exposicion(p, "gas_toxico") is True
    assert p.j.expedicion_trampas.exposicion == "gas_toxico"

    # efecto diferido del veneno: avanza el reloj y aplica daño
    salud_antes = p.j.salud
    aplicados = expedicion_trampas.al_pasar_horas(p, 15)
    assert aplicados and p.j.salud < salud_antes

    assert expedicion_trampas.usar_cuerda(p) is True
    assert p.j.expedicion_trampas.cuerda_usos == 2
    assert expedicion_trampas.recargar_equipo(p) is True
    assert pagos == [35]
    assert p.j.expedicion_trampas.mascara_filtro == 3
    assert p.j.expedicion_trampas.efectos_pendientes == []
    assert contenido.SISTEMAS.get("expedicion_trampas") == "delitos"


def test_sin_dinero_no_recarga():
    p, mensajes, pagos = _partida_falsa(puede_pagar=False)
    assert expedicion_trampas.recargar_equipo(p) is False
    assert pagos == [35]
    assert p.j.expedicion_trampas.luz_bateria == 100
    assert any("35" in m for m in mensajes)


def test_deteccion_y_bloqueo_de_mecanismo():
    p, _, _ = _partida_falsa()
    assert expedicion_trampas.detectar_trampa(p, "losa_pinchos", azar=AzarAlto()) is True
    assert "losa_pinchos" in p.j.expedicion_trampas.trampas_detectadas
    assert expedicion_trampas.bloquea_paso(p, "galeria", "camara_central") is True
    assert expedicion_trampas.bloquea_paso(p, "camara_central", "galeria") is True
    expedicion_trampas.resolver_mecanismo(p, "puerta_galeria", intento="5")
    assert expedicion_trampas.bloquea_paso(p, "galeria", "camara_central") is False


def test_al_entrar_sala_con_mascara_y_sin_mascara():
    p, _, _ = _partida_falsa()
    # gas_pozo salta al entrar: con filtros, la máscara protege
    expedicion_trampas.al_entrar_sala(p, "pozo", azar=AzarBajo())
    assert p.j.expedicion_trampas.mascara_filtro < 3
    p.j.expedicion_trampas.mascara_filtro = 0
    salud = p.j.salud
    expedicion_trampas.al_entrar_sala(p, "pozo", azar=AzarBajo())
    assert p.j.salud < salud or p.j.expedicion_trampas.exposicion == "gas_toxico"


def test_mecanismo_y_exposicion_personalizados_por_mod():
    p, _, _ = _partida_falsa()
    assert expedicion_trampas.resolver_mecanismo(p, "m_mod", "contrapeso_mod", True) is True
    assert expedicion_trampas.aplicar_exposicion(p, "esporas_mod") is True


def test_menu_equipo_y_opciones_de_sala():
    p, _, _ = _partida_falsa()
    abiertos = []

    class App:
        def abrir(self, m):
            abiertos.append(m)

        def cerrar(self, m):
            pass

    p.app = App()
    m = expedicion_trampas.menu_trampas_equipo(p)
    assert m is not None and abiertos[-1] is m
    assert any("Recargar" in o.texto for o in m.opciones)
    assert all(o.ayuda for o in m.opciones)

    sub = expedicion_trampas.ExpedicionTrampas(p)
    ops = sub.opciones_sala("galeria")
    assert ops and all(o.ayuda for o in ops)
    assert any("Desarmar" in o.texto for o in ops)
    assert any("Examinar" in o.texto for o in ops)
    # el menú de mecanismo ofrece la pista y todas las opciones
    mm = expedicion_trampas.menu_mecanismo(p, "puerta_galeria")
    assert mm is not None and len(mm.opciones) >= 5 and all(o.ayuda for o in mm.opciones)