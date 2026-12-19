"""Pruebas de los delitos sucios del campo (crimen_rural.py): se llega desde la cooperativa, cada delito paga en negro
y apunta para Hacienda, respeta su espera, si te pillan deja multa, búsqueda y antecedentes, y se apaga en Opciones y
en línea según la capacidad de delitos."""
import pytest

from juego import menus_juego
from ayudas import elegir, partida


class Azar:
    def __init__(self, *valores):
        self.valores, self.i = list(valores) or [0.99], 0

    def random(self):
        v = self.valores[min(self.i, len(self.valores) - 1)]
        self.i += 1
        return v

    def uniform(self, a, b):
        return (a + b) / 2.0


def _ir(robot, p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    return l


def _partida(robot, **opciones):
    p = partida(robot, dinero=3000, **opciones)
    p.dia = 20
    return p


def test_datos_y_menu_en_la_cooperativa(robot):
    p = _partida(robot)
    cr = p.sis.crimen_rural
    assert cr.si()
    ids = {x["id"] for x in cr.delitos()}
    assert {"pozo_ilegal", "robo_gasoil", "robo_cobre", "robo_tractor", "semillas_falsas", "etiqueta_falsa",
            "adulterar_aceite", "matadero_ilegal", "tala_ilegal", "quema_rastrojos", "incendio_forestal",
            "veneno_fauna", "verter_rios", "pelea_animales", "usura_rural"} <= ids
    for x in cr.delitos():
        assert x["horas"] > 0 and x["cada"] >= 1 and 0 <= x["riesgo"] <= 100
        assert 0 <= x["botin_min"] <= x["botin_max"] and x["multa"] >= 0 and x["gravedad"] in (1, 2, 3)
    l = _ir(robot, p, "vs_cooperativa")
    menus_juego.lugar(p, l)
    elegir(robot, "Negocios sucios del campo")
    assert robot.app.pila[-1].titulo == "Negocios sucios del campo"
    elegir(robot, "Volver")


def test_delito_bien_paga_en_negro_y_respeta_espera(robot):
    p = _partida(robot)
    cr = p.sis.crimen_rural
    dinero, negro, dia = p.j.dinero, p.hon().get("negro", 0.0), p.dia
    assert cr.hacer("robo_gasoil", Azar(0.99))
    assert p.j.dinero == dinero + 100
    assert p.hon().get("negro", 0.0) == pytest.approx(negro + 100)
    assert p.dia == dia and p.j.crimen_rural.stats["hechos"] == 1
    assert cr.puedo("robo_gasoil") == 4
    assert not cr.hacer("robo_gasoil", Azar(0.99))
    p.dia += 4
    assert cr.hacer("robo_gasoil", Azar(0.99))


def test_si_te_pillan_multa_busqueda_y_antecedentes(robot):
    p = _partida(robot)
    cr = p.sis.crimen_rural
    banco = p.j.banco
    assert cr.hacer("matadero_ilegal", Azar(0.0))
    assert p.j.banco == banco - 1500
    assert len(p.hon_antecedentes()) == 1
    assert p.j.crimen_rural.stats["pillados"] == 1
    assert p.j.puntos_busqueda > 0
    assert cr.puedo("matadero_ilegal") == 8


def test_apagado_y_en_linea_con_delitos(robot):
    p = _partida(robot, crimen_rural="no")
    cr = p.sis.crimen_rural
    assert not cr.si() and not cr.hacer("pozo_ilegal", Azar(0.99))
    p.cfg["crimen_rural"] = "normal"
    from servidor import contenido as SC
    m = SC.matriz_de({"perfil_contenido": "rol_completo"})
    p.en_servidor = True
    p.sv = {"info": {"contenido": {"v": 1, "perfil": "rol_completo", "nivel": SC.nivel_de(m), "sis": m, "limites": {}},
                     "economia": {"tope": 1}}, "funciones": ["contenido"]}
    assert cr.si()
    p.cfg["en_linea_delitos"] = False
    p.cfg["contenido_en_linea"] = "a_medida"
    assert not cr.si()