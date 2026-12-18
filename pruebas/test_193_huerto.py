"""El huerto, los árboles frutales y el invernadero de la granja (1.8.8)."""
from juego import contenido, mundo as M, huerto as H
from juego.entidades import Jugador
from editor import esquema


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


def test_bancales_invernadero_cosecha_y_venta(robot):
    p = _partida(robot)
    h = p.sis.huerto
    assert h.si() and h.opciones_menu()
    p.j.mundo_vida.granja = False
    assert "granja" in h.sembrar("lechuga")
    assert not h.opciones_menu()
    p.j.mundo_vida.granja = True
    p.j.dinero = 1000
    assert "Siembras lechuga" in h.sembrar("lechuga")
    assert "No queda ningún bancal" in h.sembrar("zanahoria")
    assert "No es estación de fresa" in h.sembrar("fresa")
    assert "1 bancales" in h.estado_txt()
    p.j.dinero = 7000
    assert "Montas un invernadero" in h.comprar_invernadero()
    assert h.st().invernadero and len(h._camas()) == 2
    assert "Ya tienes un invernadero" in h.comprar_invernadero()
    assert "bajo el invernadero" in h.sembrar("fresa")
    cama = h._camas()[0]
    cama["agua"] = 10.0
    assert "Riegas el huerto" in h.regar()
    assert all(c["agua"] == 100.0 for c in h._camas() if c.get("cultivo"))
    p.dia = 5
    assert "lechuga" in h.cosechar_camas()
    assert h.st().cosecha.get("lechuga") == 30 and len(h.st().cosecha) == 1
    assert p.j.huerto.stats["cosechas"] == 1 and p.j.huerto.stats["kilos"] == 30
    p.dia = 6
    assert "fresa" in h.cosechar_camas()
    assert h.st().cosecha.get("fresa") == 25
    antes = p.j.dinero
    assert "Vendes la cosecha del huerto" in h.vender_cosecha()
    assert p.j.dinero > antes and p.j.huerto.cosecha == {}
    assert p.j.huerto.stats["ventas"] > 0
    assert "No tienes cosecha" in h.vender_cosecha()
    assert "No hay nada sembrado" in h.regar()
    assert "nada" in h.estado_txt()


def test_arboles_frutales_cosecha_periodica_limite_y_sequia(robot):
    p = _partida(robot)
    h = p.sis.huerto
    p.j.dinero = 5000
    assert "Plantas un manzano" in h.plantar_arbol("manzano")
    assert h.st().arboles[0]["especie"] == "manzano"
    assert "Ningún árbol" in h.cosechar_arboles()
    a = h.st().arboles[0]
    a["plantado"] = -9
    a["ultima"] = 0
    assert h.arbol_listo(a)
    assert "Recoges la fruta" in h.cosechar_arboles()
    assert h.st().cosecha.get("manzano") == 80 and a["ultima"] == 1
    assert not h.arbol_listo(a)
    p.j.dinero = 0
    h.st().cosecha = {"manzano": 10}
    assert "Vendes la cosecha del huerto" in h.vender_cosecha()
    assert p.j.dinero > 0 and h.st().cosecha == {}
    for _ in range(H.AJ.entero("huerto_max_arboles") - 1):
        p.j.dinero = 5000
        h.plantar_arbol("olivo")
    assert len(h.st().arboles) == H.AJ.entero("huerto_max_arboles")
    p.j.dinero = 5000
    assert "todos los árboles" in h.plantar_arbol("olivo")
    # un bancal al aire libre se seca y se pierde si no se riega
    p.j.dinero = 1000
    h.sembrar("lechuga")
    cama = h._camas()[0]
    cama["agua"] = 20.0
    h._al_dia()
    assert cama["salud"] < 100.0
    for _ in range(10):
        h._al_dia()
    assert h._camas()[0].get("cultivo") is None
    # con invernadero el bancal gasta menos agua
    p.j.dinero = 7000
    h.comprar_invernadero()
    p.j.dinero = 1000
    h.sembrar("fresa")
    c = next(x for x in h._camas() if x.get("cultivo") == "fresa")
    c["agua"] = 50.0
    h._al_dia()
    assert c["agua"] == 38.0 and c["salud"] == 100.0


def test_guardado_opcion_editor_y_paridad():
    d = M.cargar_datos(con_mods=False, traducir=False)
    assert "huerto" in M.SECCIONES_EVOLUCION and d["huerto"]
    serie = d["huerto"][0]
    assert set(H.AJ._n) | set(H.AJ._l) <= set(serie)
    assert "ajuste_huerto" in esquema.ESQUEMAS and any(s[0] == "huerto" for s in esquema.SECCIONES)
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_huerto"]["campos"]}
    assert set(H.AJ._n) | set(H.AJ._l) <= campos
    vistos = {}

    def si_no(k, titulo, ayuda=""):
        vistos[k] = (titulo, ayuda)
        return k
    assert H.opciones(si_no) == ["huerto"] and "huerto" in vistos
    assert contenido.SISTEMAS["huerto"] == "vida"
    j = Jugador()
    j.huerto.invernadero = True
    j.huerto.camas = [{"cultivo": "fresa", "siembra": 2, "salud": 90.0, "agua": 80.0}]
    j.huerto.arboles = [{"especie": "manzano", "plantado": 1, "ultima": 0}]
    j.huerto.cosecha = {"fresa": 10}
    j2 = Jugador()
    j2.de_dict(j.a_dict())
    assert j2.huerto.invernadero and j2.huerto.camas[0]["cultivo"] == "fresa"
    assert j2.huerto.arboles[0]["especie"] == "manzano" and j2.huerto.cosecha == {"fresa": 10}
    p_cfg = {"huerto": False}
    assert not p_cfg["huerto"]