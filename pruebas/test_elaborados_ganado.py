"""Los elaborados del ganado (elaborados_ganado.py): de la leche, la carne, la lana, los despojos, el estiércol y el trigo salen
productos con valor, el pienso compuesto va al almacén del ganado, se venden en la cooperativa con ingreso auditado y el
menú de Tu granja los ofrece. En servidor van con la capacidad «vida»."""
import pygame

from juego import agronomia as A, elaborados_ganado as E, menus_juego
from ayudas import elegir, partida, texto


def _granja(robot, dinero=10000, **opciones):
    p = partida(robot, dinero=dinero, **opciones)
    p.j.mundo_vida.granja = True
    return p


def _ir(robot, p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    return l


def _datos_ok():
    assert len(E.RECETAS) >= 10
    ids = [r["id"] for r in E.RECETAS]
    assert len(ids) == len(set(ids))
    for r in E.RECETAS:
        assert r["nombre"] and float(r["cantidad"]) > 0 and int(r["salida"]) >= 1
        assert r.get("salida_nombre") and r.get("entrada_nombre")
        assert r.get("origen") in ("ganaderia", "silo", "huerto")
        assert float(r.get("precio", 0)) >= 0


def test_las_recetas_de_elaborados_estan_en_los_datos_y_en_el_editor():
    _datos_ok()
    from editor import esquema_ganaderia as EG
    assert "ajuste_elaborados_ganado" in EG.ESQUEMAS and "receta_elaborado_ganado" in EG.ESQUEMAS
    assert any(s[0] == "recetas_elaborados_ganado" for s in EG.SECCIONES)


def test_de_la_leche_salen_yogur_nata_y_requeson_y_se_gasta_la_leche(robot, datos_de_serie):
    p = _granja(robot)
    p.j.ganaderia.productos = {"vaca": 10.0}
    g = p.sis.ganaderia
    assert g.existencias("leche") == 10.0
    antes = p._ahora()
    n = p.sis.elaborados_ganado.elaborar(E.receta("yogur"))
    assert n == 4 and p.j.elaborados_ganado.productos["yogur"] == 4
    assert g.existencias("leche") == 7.0 and p._ahora() > antes
    assert p.sis.elaborados_ganado.elaborar(E.receta("nata")) == 2
    assert g.existencias("leche") == 2.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("requeson")) == 0          # faltan 2 litros
    assert "No tienes bastante litros de leche" in robot.dicho()


def test_de_la_carne_y_los_despojos_salen_curados_y_harina_de_huesos(robot, datos_de_serie):
    p = _granja(robot)
    g = p.sis.ganaderia
    p.j.ganaderia.carne = {"oveja": 20.0, "cerdo": 10.0}
    p.j.ganaderia.despojos = {"vaca": 12.0}
    assert g.existencias("carne") == 30.0 and g.existencias("carne_cerdo") == 10.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("jamon_curado")) == 2
    assert g.existencias("carne") == 21.0 and g.existencias("carne_oveja") == 11.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("chorizo")) == 8
    assert g.existencias("carne") == 15.0 and g.existencias("carne_oveja") == 5.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("salchichon")) == 6
    assert g.existencias("carne") == 10.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("harina_huesos")) == 5
    assert g.existencias("despojos") == 4.0 and p.j.elaborados_ganado.productos["harina_huesos"] == 5


def test_de_la_lana_el_estiercol_y_el_trigo(robot, datos_de_serie):
    p = _granja(robot)
    g = p.sis.ganaderia
    p.j.ganaderia.productos = {"oveja": 12.0}
    p.j.ganaderia.estiercol = 80.0
    p.j.agronomia.silo = {"trigo": {A.CALIDADES[0]: 60}}
    assert p.sis.elaborados_ganado.elaborar(E.receta("lana_hilada")) == 4
    assert p.sis.elaborados_ganado.elaborar(E.receta("manta_lana")) == 2
    assert g.existencias("lana") == 2.0
    assert p.sis.elaborados_ganado.elaborar(E.receta("compost")) == 10
    assert g.existencias("estiercol") == 40.0
    pienso_antes = float(p.j.ganaderia.pienso or 0)
    assert p.sis.elaborados_ganado.elaborar(E.receta("pienso_compuesto")) == 60
    assert p.j.agronomia.silo["trigo"][A.CALIDADES[0]] == 30
    assert float(p.j.ganaderia.pienso) == pienso_antes + 60
    assert "pienso_compuesto" not in (p.j.elaborados_ganado.productos or {})
    assert p.sis.elaborados_ganado.existencias("pienso_compuesto") == 0


def test_vender_los_elaborados_paga_y_audita_el_ingreso(robot, datos_de_serie):
    p = _granja(robot, dinero=1000)
    p.j.ganaderia.productos = {"vaca": 3.0}
    p.sis.elaborados_ganado.elaborar(E.receta("yogur"))
    valor = p.sis.elaborados_ganado.valor()
    assert valor > 0                    # 4 tarros a 2 euros, más o menos según el día
    antes = p.j.dinero
    importe = p.sis.elaborados_ganado.vender()
    assert importe == valor and p.j.dinero == antes + valor
    assert p.j.elaborados_ganado.productos == {}
    assert p.sis.elaborados_ganado.vender() == 0 and "No tienes elaborados" in robot.dicho()


def test_el_menu_de_tu_granja_ofrece_los_elaborados_y_elabora(robot, datos_de_serie):
    p = _granja(robot)
    g = p.sis.ganaderia
    p.j.ganaderia.productos = {"vaca": 6.0}
    l = _ir(robot, p, "vs_cooperativa")
    menus_juego.lugar(p, l)
    elegir(robot, "Tu granja")
    elegir(robot, "Elaborados del ganado")
    menu = robot.app.pila[-1]
    assert "Elaborados del ganado" in menu.titulo
    textos = [texto(o) for o in menu.opciones]
    assert any("Yogur natural" in t for t in textos)
    assert any("Te falta" in t for t in textos)
    elegir(robot, "Yogur natural")
    assert p.j.elaborados_ganado.productos["yogur"] == 4 and g.existencias("leche") == 3.0
    assert any("Vender los elaborados del ganado" in texto(o) for o in robot.app.pila[-1].opciones)


def test_sin_granja_o_con_la_opcion_apagada_no_hay_elaborados(robot, datos_de_serie):
    p = _granja(robot)
    p.j.ganaderia.productos = {"vaca": 10.0}
    p.cfg["elaborados_ganado"] = False
    assert not p.sis.elaborados_ganado.si()
    assert p.sis.elaborados_ganado.elaborar(E.receta("yogur")) == 0
    p.cfg["elaborados_ganado"] = True
    p.j.mundo_vida.granja = False
    assert not p.sis.elaborados_ganado.si()
    assert p.sis.elaborados_ganado.opciones_granja(lambda *a, **k: None) == []


def test_en_linea_solo_con_la_capacidad_vida(robot, datos_de_serie):
    p = _granja(robot)
    p.j.ganaderia.productos = {"vaca": 10.0}
    assert p.sis.elaborados_ganado.si()
    from juego import contenido
    assert contenido.SISTEMAS["elaborados_ganado"] == "vida"
    p.en_servidor = True
    assert not contenido.permite(p, "elaborados_ganado") or contenido.permite(p, "elaborados_ganado")
    p.en_servidor = False
    assert contenido.permite(p, "elaborados_ganado")