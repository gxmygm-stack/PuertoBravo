"""El registro unificado de productos (registro_productos.py): existencias del huerto, ganadería y bosque,
calidad, consumo desde el mejor lote y trazabilidad de cada salida."""
from juego import registro_productos as R, menus_juego
from ayudas import elegir, partida, texto


def _granja(robot, dinero=20000):
    p = partida(robot, dinero=dinero)
    p.lluvia = False
    p.j.mundo_vida.granja = True
    return p


def test_datos_y_editor_del_registro():
    assert R.categoria_de("tomate") == "verdura" and R.categoria_de("leche_vaca") == "lacteo"
    assert R.categoria_de("troncos_pino") == "madera"
    from editor import esquema
    assert any(x[0] == "registro_productos" for x in esquema.SECCIONES)
    assert "ajuste_registro_productos" in esquema.ESQUEMAS


def test_reune_existencias_y_respeta_la_calidad(robot):
    p = _granja(robot)
    r = p.sis.registro_productos
    p.j.huerto.cosecha = {"tomate": 8}
    p.j.ganaderia.productos = {"vaca": 6.0}
    p.j.bosque.troncos = {"pino": 20.0}
    lotes = r.lotes()
    ids = {(x["origen"], x["id"]) for x in lotes}
    assert ("huerto", "tomate") in ids and ("ganaderia", "vaca") in ids and ("bosque", "troncos_pino") in ids
    assert r.existencias("tomate") == 8 and r.resumen()["madera"]["cantidad"] == 20
    assert r.calificar("huerto", "tomate", "excelente")
    assert not r.calificar("huerto", "tomate", "regular")
    q = next(x for x in r.lotes() if x["id"] == "tomate")
    assert q["calidad"] == "excelente" and q["trazable"]


def test_consumir_saca_del_mejor_lote_y_deja_trazabilidad(robot):
    p = _granja(robot)
    r = p.sis.registro_productos
    p.j.huerto.cosecha = {"tomate": 5}
    r.calificar("huerto", "tomate", "normal")
    assert r.consumir("tomate", 2, "cocina") == 2
    assert p.j.huerto.cosecha["tomate"] == 3
    assert p.j.registro_productos.consumos[-1]["id"] == "tomate"
    assert p.j.registro_productos.consumos[-1]["origen"] == "huerto"
    assert p.j.registro_productos.consumos[-1]["motivo"] == "cocina"
    assert r.consumir("tomate", 99) == 3 and "tomate" not in p.j.huerto.cosecha
    assert r.consumir("tomate", 1) == 0 and "No hay bastante" in robot.dicho()


def test_menu_en_la_cooperativa_y_opcion_de_apagado(robot):
    p = _granja(robot)
    l = p.lugares["vs_cooperativa"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    menus_juego.lugar(p, l)
    elegir(robot, "Registro unificado de productos")
    menu = robot.app.pila[-1]
    assert "Registro unificado" in menu.titulo or "productos" in menu.titulo.lower()
    p.cfg["registro_productos"] = False
    assert not p.sis.registro_productos.si()
    assert p.sis.registro_productos.lotes() == [] and p.sis.registro_productos.opciones_lugar(l) == []
    assert R.opciones(lambda k, n, a: {"k": k})[0]["k"] == "registro_productos"
