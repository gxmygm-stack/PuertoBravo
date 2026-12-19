"""Pruebas de las operaciones y emergencias del campo (operaciones_rurales.py): se llega desde la cooperativa, si sale
bien paga la administración con ingreso auditado y suben vecinos y cooperativa; si sale mal, salud y sin paga; respeta
la espera, se apaga en Opciones y va con la vida diaria también en línea."""
import pytest

from juego import menus_juego
from ayudas import elegir, partida


class Azar:
    def __init__(self, valor=0.99):
        self.valor = valor

    def random(self):
        return self.valor


def _ir(robot, p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    return l


def _partida(robot, **opciones):
    p = partida(robot, dinero=2000, **opciones)
    p.dia = 20
    return p


def test_datos_y_menu_en_la_cooperativa(robot):
    p = _partida(robot)
    op = p.sis.operaciones_rurales
    assert op.si()
    ids = {x["id"] for x in op.operaciones()}
    assert {"incendio_forestal", "rescate_riada", "rescate_montana", "fuego_vertedero", "retirada_arbol",
            "operativo_vertidos", "redada_matadero", "redada_aceite", "rescate_animales", "persecucion_tractor",
            "cordón_sanitario", "inspeccion_alimentos"} <= ids
    for x in op.operaciones():
        assert x["horas"] > 0 and x["cada"] >= 1 and 0 < x["exito_pct"] <= 100
        assert x["premio"] >= 0 and x["herida"] >= 0 and x["exito"] and x["fallo"]
    l = _ir(robot, p, "vs_cooperativa")
    menus_juego.lugar(p, l)
    elegir(robot, "Operaciones y emergencias del campo")
    assert robot.app.pila[-1].titulo == "Operaciones y emergencias del campo"
    elegir(robot, "Volver")


def test_si_sale_bien_cobra_prestigio_y_espera(robot):
    p = _partida(robot)
    op = p.sis.operaciones_rurales
    banco, ciud, dia = p.j.banco, p.j.ciudadania, p.dia
    assert op.hacer("incendio_forestal", Azar(0.0))
    assert p.j.banco == banco + 300
    assert p.j.ciudadania == pytest.approx(ciud + 3.0)
    assert p.j.campo_vida.coop == 3
    assert p.dia == dia and p.j.operaciones_rurales.stats["logros"] == 1
    assert op.puedo("incendio_forestal") == 7
    assert not op.hacer("incendio_forestal", Azar(0.0))
    p.dia += 7
    assert op.hacer("incendio_forestal", Azar(0.0))


def test_si_sale_mal_pierde_salud_y_no_cobra(robot):
    p = _partida(robot)
    op = p.sis.operaciones_rurales
    banco, salud = p.j.banco, p.j.salud
    assert op.hacer("rescate_riada", Azar(0.99))
    assert p.j.banco == banco and p.j.salud == pytest.approx(salud - 15)
    assert p.j.operaciones_rurales.stats["fallos"] == 1
    assert op.puedo("rescate_riada") == 7


def test_apagado_y_en_linea(robot):
    p = _partida(robot, operaciones_rurales=False)
    op = p.sis.operaciones_rurales
    assert not op.si() and not op.hacer("retirada_arbol", Azar(0.0))
    p.cfg["operaciones_rurales"] = True
    from servidor import contenido as SC
    m = SC.matriz_de({"perfil_contenido": "rol_completo"})
    p.en_servidor = True
    p.sv = {"info": {"contenido": {"v": 1, "perfil": "rol_completo", "nivel": SC.nivel_de(m), "sis": m, "limites": {}},
                     "economia": {"tope": 1}}, "funciones": ["contenido"]}
    assert op.si()
