"""La herboristería (herbolaria.py): jardín medicinal, secado, preparados vendidos con ingreso auditado y remedio
veterinario con periodo de retirada del ganado. En servidor va con la capacidad «vida»."""
from juego import herbolaria as H, menus_juego
from ayudas import elegir, partida, texto


def _granja(robot, dinero=10000, **opciones):
    p = partida(robot, dinero=dinero, **opciones)
    p.lluvia = False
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


def _enfermo(p):
    p.j.ganaderia.rebano = {"vaca": {"adultos": 1, "crias": [], "gestantes": [], "salud": 70.0, "hambre": 10.0, "enfermo": 4}}
    p.j.ganaderia.brotes = {"vaca": {"id": "mastitis", "dias": 2, "enfermos": 1}}
    p.j.ganaderia.productos = {"vaca": 5.0}


def test_las_plantas_y_recetas_estan_en_los_datos_y_en_el_editor():
    assert len(H.PLANTAS) >= 6 and len(H.RECETAS) >= 5
    assert len({x["id"] for x in H.PLANTAS}) == len(H.PLANTAS)
    assert len({x["id"] for x in H.RECETAS}) == len(H.RECETAS)
    for x in H.PLANTAS:
        assert x["nombre"] and int(x["dias"]) >= 1 and float(x["kg"]) > 0 and int(x["semilla"]) >= 0
        assert x["siembra"] and x["crece"]
    for r in H.RECETAS:
        assert r["nombre"] and r["planta"] and float(r["kg"]) > 0 and int(r["sale"]) >= 1
        assert r.get("una") and r.get("unidades") and float(r["precio"]) > 0
        assert H.planta(r["planta"]) is not None
    from editor import esquema
    for sec in ("herbolaria", "plantas_medicinales", "recetas_herbolaria"):
        assert any(s[0] == sec for s in esquema.SECCIONES)
    assert "planta_medicinal" in esquema.ESQUEMAS and "receta_herbolaria" in esquema.ESQUEMAS


def test_sembrar_crecer_cosechar_y_secar(robot):
    p = _granja(robot)
    h, st = p.sis.herbolaria, p.j.herbolaria
    manzanilla = H.planta("manzanilla")
    dinero = p.j.dinero
    assert h.sembrar(manzanilla)
    assert p.j.dinero == dinero - manzanilla["semilla"] and len(st.parcelas) == 1
    assert h.listas() == []
    for _ in range(manzanilla["dias"]):
        h._al_dia()
    assert len(h.listas()) == 1
    assert h.cosechar() == manzanilla["kg"] and st.frescas["manzanilla"] == manzanilla["kg"]
    assert st.parcelas == []
    seco = h.secar("manzanilla")
    assert seco == manzanilla["kg"] // 2 and st.secas["manzanilla"] == seco
    assert "manzanilla" not in st.frescas


def test_preparar_vender_y_auditar_el_ingreso(robot):
    p = _granja(robot, dinero=1000)
    h, st = p.sis.herbolaria, p.j.herbolaria
    st.secas = {"manzanilla": 4.0}
    infusion = H.receta("infusion")
    assert h.elaborar(infusion) == infusion["sale"]
    assert st.productos["infusion"] == infusion["sale"] and st.secas["manzanilla"] == 2.0
    valor = h.valor()
    assert valor > 0
    antes = p.j.dinero
    importe = h.vender()
    assert importe == valor and p.j.dinero == antes + valor
    assert st.productos == {}
    assert "cooperativa" in robot.dicho()


def test_el_remedio_veterinario_cura_el_ganado_y_deja_retirada(robot):
    p = _granja(robot)
    h, g = p.sis.herbolaria, p.sis.ganaderia
    _enfermo(p)
    p.j.herbolaria.productos = {"remedio_vet": 1}
    assert h.curar_ganado()
    assert not g.hay_enfermos() and not p.j.ganaderia.brotes
    assert "remedio_vet" not in p.j.herbolaria.productos
    assert p.j.ganaderia.retirada["vaca"] > p.dia
    productos = dict(p.j.ganaderia.productos)
    antes = p.j.dinero
    txt = g.vender_productos()
    assert "periodo de retirada" in txt and p.j.ganaderia.productos == productos and p.j.dinero == antes
    adultos = g.adultos("vaca")
    txt = g.sacrificar("vaca")
    assert "periodo de retirada" in txt and g.adultos("vaca") == adultos
    p.dia += int(p.j.ganaderia.retirada["vaca"] - p.dia) + 1
    g.vender_productos()
    assert not p.j.ganaderia.productos and p.j.dinero > antes


def test_el_menu_de_tu_granja_ofrece_la_herboristeria_y_siembra(robot):
    p = _granja(robot)
    l = _ir(robot, p, "vs_cooperativa")
    menus_juego.lugar(p, l)
    elegir(robot, "Tu granja")
    elegir(robot, "Jardín medicinal y herboristería")
    menu = robot.app.pila[-1]
    assert "Jardín medicinal y herboristería" in menu.titulo
    textos = [texto(o) for o in menu.opciones]
    assert any("Sembrar manzanilla" in t for t in textos)
    elegir(robot, "Sembrar manzanilla")
    assert len(p.j.herbolaria.parcelas) == 1 and p.j.herbolaria.parcelas[0]["planta"] == "manzanilla"


def test_apagada_por_opciones_o_sin_granja_no_hay_herboristeria(robot):
    p = _granja(robot)
    assert p.sis.herbolaria.si()
    p.cfg["herbolaria"] = False
    assert not p.sis.herbolaria.si()
    assert p.sis.herbolaria.sembrar(H.planta("menta")) is False
    assert H.opciones(lambda k, n, a: {"k": k, "n": n, "a": a})[0]["k"] == "herbolaria"
    assert p.sis.herbolaria.opciones_granja(lambda *a, **k: None) == []

def test_la_herboristeria_amplia_plantas_y_preparados(robot):
    """Salvia, valeriana, aloe vera, cardo mariano, ortiga e hinojo con sus preparados y cadena completa."""
    for ident in ("salvia", "valeriana", "aloe", "cardo_mariano", "ortiga", "hinojo"):
        x = H.planta(ident)
        assert x and x["dias"] >= 5 and x["kg"] > 0 and x["semilla"] > 0 and x["siembra"] and x["crece"]
    for ident in ("infusion_valeriana", "gel_aloe", "tintura_cardom", "infusion_salvia", "jarabe_hinojo", "cataplasma_ortiga"):
        r = H.receta(ident)
        assert r and H.planta(r["planta"]) is not None and r["kg"] > 0 and r["sale"] > 0 and r["precio"] > 0
    p = _granja(robot, dinero=1000)
    h, st = p.sis.herbolaria, p.j.herbolaria
    x = H.planta("valeriana")
    assert h.sembrar(x)
    for _ in range(x["dias"]):
        h._al_dia()
    assert h.cosechar() == x["kg"]
    h.secar("valeriana")
    assert st.secas["valeriana"] == x["kg"] // 2
    r = H.receta("infusion_valeriana")
    assert h.elaborar(r) == r["sale"]
    assert st.productos["infusion_valeriana"] == r["sale"]
    antes = p.j.dinero
    assert h.vender() > 0 and p.j.dinero > antes

