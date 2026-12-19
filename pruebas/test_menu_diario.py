"""El menú diario del restaurante (menu_diario.py): platos del obrador, tope diario, precio de carta e ingreso auditado."""
from juego import menu_diario as M, agroindustria as A, menus_juego
from ayudas import elegir, partida, texto


def _p(robot, dinero=5000):
    p = partida(robot, dinero=dinero)
    p.lluvia = False
    p.j.mundo_vida.granja = True
    return p


def test_datos_recetas_y_editor():
    ids = {r["id"] for r in A.RECETAS}
    assert {"pan", "pasta", "cerveza", "sidra", "tomate_frito", "yogur"} <= ids
    from editor import esquema
    assert any(x[0] == "menu_diario" for x in esquema.SECCIONES)
    assert "ajuste_menu_diario" in esquema.ESQUEMAS
    assert M.opciones(lambda k, n, a: {"k": k})[0]["k"] == "menu_diario"


def test_platos_del_dia_estables_y_con_recargo(robot):
    p = _p(robot)
    m = p.sis.menu_diario
    platos = m.platos_hoy()
    assert platos and len(platos) <= M.AJ.entero("platos_dia")
    assert [r["id"] for r in platos] == [r["id"] for r in m.platos_hoy()]
    r = platos[0]
    assert m.precio_racion(r) == max(1, int(round(float(r["precio"]) * 1.25)))


def test_servir_raciones_tope_y_ingreso(robot):
    p = _p(robot, dinero=1000)
    m, st = p.sis.menu_diario, p.j.menu_diario
    r = m.platos_hoy()[0]
    p.j.agroindustria.producto = {r["id"]: 10}
    dinero = p.j.dinero
    esperado = m.precio_racion(r)
    assert m.servir(r["id"], 2) == esperado * 2
    assert p.j.dinero == dinero + esperado * 2
    assert p.j.agroindustria.producto[r["id"]] == 8
    assert m.vendidos_hoy() == 2 and st.stats["raciones"] == 2
    assert m.servir(r["id"], 99) == esperado * 4
    assert m.raciones_restantes() == 0
    assert m.servir(r["id"], 1) == 0 and "raciones" in robot.dicho()
    p.dia += 1
    assert m.raciones_restantes() == M.AJ.entero("raciones_dia")


def test_menu_en_el_bar(robot):
    p = _p(robot)
    l = p.lugares["bar_gaviota"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    menus_juego.lugar(p, l)
    elegir(robot, "Menú del día del restaurante")
    menu = robot.app.pila[-1]
    assert "Menú del día" in menu.titulo or "menú" in menu.titulo.lower()
    p.cfg["menu_diario"] = False
    assert not p.sis.menu_diario.si() and p.sis.menu_diario.opciones_lugar(l) == []

