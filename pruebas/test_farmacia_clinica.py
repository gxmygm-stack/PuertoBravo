"""La farmacia clínica (farmacia_clinica.py): receta, botiquín, caducidad, tomas, efectos e interacciones."""
from juego import farmacia_clinica as F, menus_juego
from ayudas import elegir, partida, texto


def _p(robot, dinero=5000):
    p = partida(robot, dinero=dinero)
    p.lluvia = False
    return p


def test_datos_y_editor_de_la_farmacia_clinica():
    assert len(F.MEDICAMENTOS) >= 6
    assert F.medicamento("antiviral")["receta"] and not F.medicamento("antigripal")["receta"]
    from editor import esquema
    for sec in ("farmacia_clinica", "medicamentos"):
        assert any(x[0] == sec for x in esquema.SECCIONES)
    assert "medicamento" in esquema.ESQUEMAS and "ajuste_farmacia_clinica" in esquema.ESQUEMAS
    assert F.opciones(lambda k, n, a: {"k": k})[0]["k"] == "farmacia_clinica"


def test_comprar_otc_receta_y_caducidad(robot):
    p = _p(robot)
    f, st = p.sis.farmacia_clinica, p.j.farmacia_clinica
    assert f.comprar("antigripal", 2) == 2
    assert f.unidades("antigripal") == 2 and st.medicinas["antigripal"]["caduca"] == p.dia + F.AJ.entero("caduca_dias")
    assert f.comprar("antiviral", 1) == 0 and "receta" in robot.dicho().lower()
    p.j.salud_vida.receta = "gripe"
    assert f.comprar("antiviral", 1) == 1 and f.unidades("antiviral") == 1
    p.dia += F.AJ.entero("caduca_dias") + 1
    f._al_dia(dia=p.dia)
    assert f.unidades("antigripal") == 0 and f.unidades("antiviral") == 0
    assert st.stats["caducadas"] == 3 and "caducado" in robot.dicho()


def test_tomar_acorta_enfermedad_y_anota_efecto(robot):
    p = _p(robot)
    f, st = p.sis.farmacia_clinica, p.j.farmacia_clinica
    f.comprar("antigripal", 2)
    assert p.sis.salud.enfermar("resfriado", hablar=False)
    hasta = p.j.salud_vida.enferma["hasta"]
    assert not f.tomar("sales")  # no tienes
    assert f.tomar("antigripal") and f.unidades("antigripal") == 1
    assert p.j.salud_vida.enferma["hasta"] <= min(hasta, p.dia + 1)
    assert f.efecto_activo("sueño") and st.efectos[0]["de"] == "antigripal"
    assert st.stats["tomas"] == 1


def test_interaccion_medicamentosa(robot):
    p = _p(robot)
    f, st = p.sis.farmacia_clinica, p.j.farmacia_clinica
    f.comprar("antigripal", 1)
    f.comprar("paracetamol", 1)
    p.sis.salud.enfermar("resfriado", hablar=False)
    assert f.tomar("antigripal")
    p.sis.salud.curar(False)
    p.sis.salud.enfermar("resaca", hablar=False)
    salud_antes = getattr(p.j, "salud", 100)
    assert f.tomar("paracetamol")
    assert st.stats["interacciones"] == 1
    assert st.efectos[-1]["hasta"] == p.dia + 2
    assert getattr(p.j, "salud", 100) <= salud_antes
    assert "Cuidado" in robot.dicho()


def test_menu_en_la_farmacia(robot):
    p = _p(robot)
    l = p.lugares["farmacia"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    robot.frames(1)
    menus_juego.lugar(p, l)
    elegir(robot, "Botiquín y farmacia clínica")
    menu = robot.app.pila[-1]
    assert "botiquín" in menu.titulo.lower() or "farmacia" in menu.titulo.lower()
    assert any("Antigripal" in texto(o) for o in p.sis.farmacia_clinica.opciones_farmacia())
    p.cfg["farmacia_clinica"] = False
    assert not p.sis.farmacia_clinica.si()
    assert p.sis.farmacia_clinica.opciones_lugar(l) == []
