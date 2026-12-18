"""Conflictos del campo: robos, defensa, jabalíes, furtivos, persecuciones y fincas (1.8.8)."""
from juego import contenido, campo_conflictos as C
from juego.entidades import Jugador


def _partida(robot):
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["patrullas_calle"] = False
    p.cfg["ambulancias"] = False
    p.cfg["charla_peatones"] = "nada"
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    p.lluvia = False
    p.dia = 1
    p.reloj = 600
    p.j.mundo_vida.granja = True
    return p


def test_robo_de_ganado_solo_de_noche_y_una_vez_al_día(robot):
    p = _partida(robot)
    c = p.sis.campo_conflictos
    assert c.si() and c.opciones_menu()
    p.reloj = 600
    assert "noche" in c.robar_ganado()
    p.reloj = 22 * 60
    p.j.dinero = 0
    p.j.estrellas = 0
    antes = (p.j.dinero, p.j.estrellas)
    assert c.robar_ganado()
    assert p.j.dinero > antes[0] or p.j.estrellas > antes[1]
    assert c.st().ultima["robo"] == p.dia
    assert "Hoy ya has movido" in c.robar_ganado()


def test_defensa_de_la_granja_y_espera(robot):
    p = _partida(robot)
    c = p.sis.campo_conflictos
    p.j.salud = 100.0
    texto = c.defender_granja()
    assert "cuatreros" in texto
    assert c.st().ultima["defensa"] == p.dia
    assert "no vuelve hasta mañana" in c.defender_granja()
    p.j.mundo_vida.granja = False
    assert "granja" in c.defender_granja()


def test_jabalies_espantados_o_cosecha_perdida(robot):
    p = _partida(robot)
    c = p.sis.campo_conflictos
    p.j.dinero = 0
    p.j.salud = 100.0
    texto = c.jabalies()
    assert texto
    assert p.j.dinero > 0 or p.j.salud < 100.0
    assert "ya han pasado" in c.jabalies()


def test_furtivos_persecucion_y_finca(robot):
    p = _partida(robot)
    c = p.sis.campo_conflictos
    p.j.salud = 100.0
    assert c.patrulla_forestal()
    assert "cambian de monte" in c.patrulla_forestal()
    p.j.veh = None
    assert "vehículo" in c.persecucion_rural()
    p.j.veh = object()
    p.j.dinero = 0
    p.j.salud = 100.0
    assert c.persecucion_rural()
    assert p.j.dinero > 0 or p.j.salud < 100.0
    p.j.banda_gente = [{"id": 1, "baja": False}, {"id": 2, "baja": False}]
    p.j.salud = 100.0
    texto = c.guerra_finca()
    assert texto
    if c.st().fincas:
        p.j.dinero = 0
        c._al_dia()
        assert p.j.dinero == 120
    p.j.banda_gente.append({"id": 3, "baja": False})
    assert "una semana" in c.guerra_finca()


def test_capacidad_opciones_y_guardado(robot):
    assert contenido.SISTEMAS["campo_conflictos"] == "vida"
    vistos = {}

    def si_no(k, titulo, ayuda=""):
        vistos[k] = (titulo, ayuda)
        return k
    assert C.opciones(si_no) == ["campo_conflictos"] and "campo_conflictos" in vistos
    j = Jugador()
    j.campo_conflictos.robos = 3
    j.campo_conflictos.fincas = 1
    j.campo_conflictos.ultima = {"robo": 4}
    j2 = Jugador()
    j2.de_dict(j.a_dict())
    assert j2.campo_conflictos.robos == 3 and j2.campo_conflictos.fincas == 1
    assert j2.campo_conflictos.ultima == {"robo": 4}