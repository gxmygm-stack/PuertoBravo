"""La apicultura (apicultura.py): colmenas en la granja, cosecha de miel y cera, elaborados, polinización del huerto,
varroa y tratamiento, venta auditada, opciones, datos y editor."""
import json
import os

from juego import apicultura as A, config, contenido, huerto, ocio, opciones_dep, rutas, trabajos_mundo as TM
from juego.menus import Opcion
from ayudas import partida


def _granja(robot, dinero=2000, dia=15, **opciones):
    """Partida con granja y el día 15 (primavera, tiempo de cosecha de las colmenas)."""
    p = partida(robot, dinero=dinero, **opciones)
    p.dia = dia
    p.lluvia = False
    p.j.mundo_vida.granja = True
    return p


def test_la_opcion_los_grados_y_los_datos_estan_en_su_sitio():
    assert config.POR_DEFECTO["apicultura"] == "normal"
    assert config.OPCIONES["apicultura"] == ["normal", "tranquila", "no"]
    assert "apicultura" in opciones_dep.FOTO and contenido.SISTEMAS["apicultura"] == "vida"
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)
    assert set(d["apicultura"][0]) == set(A.AJ._n) | set(A.AJ._l) | {"id"}
    rec = {r["id"]: r for r in d["recetas_apicultura"]}
    assert set(rec) == {"velas_cera", "jabon_miel", "dulces_miel"}
    for r in rec.values():
        assert r["entrada"] in ("miel", "cera") and r["sale"] >= 1 and r["precio"] > 0
    from editor import esquema
    assert {"ajuste_apicultura", "receta_apicultura"} <= set(esquema.ESQUEMAS)


def test_se_montan_colmenas_se_cosecha_y_se_polINIZA(robot):
    p = _granja(robot)
    assert ocio.estacion(p)[0] == "primavera" and TM.estacion(p) == "primavera"
    ap = p.sis.apicultura
    dinero = p.j.dinero
    assert ap.comprar_colmena() == 1
    assert p.j.apicultura.colmenas == 1 and p.j.dinero == dinero - A.AJ.entero("precio_colmena")
    assert ap.recolectar() == 0.0                          # el mismo día no hay cosecha
    assert ap.dias_para_cosecha() == A.AJ.entero("dias_cosecha")
    p.dia += A.AJ.entero("dias_cosecha")
    miel = ap.recolectar()
    assert miel == round(A.AJ("miel_dia") * A.AJ.entero("dias_cosecha"), 2)
    assert p.j.apicultura.cera == round(A.AJ("cera_dia") * A.AJ.entero("dias_cosecha"), 2)
    # la polinización: sube con las colmenas sanas, se recorta al máximo y desaparece en invierno
    p.j.apicultura.colmenas = 10
    assert ap.bono_polinizacion() == 20.0
    p.j.apicultura.colmenas = 12
    assert ap.bono_polinizacion() == float(A.AJ("bono_max"))
    p.j.apicultura.colmenas = 10
    p.j.apicultura.enfermas = True
    assert ap.bono_polinizacion() == 10.0
    p.dia = 9                                              # invierno
    assert ap.bono_polinizacion() == 0.0
    assert p.sis.huerto._bono_polinizacion() == 0.0


def test_la_varroa_baja_la_cosecha_y_el_tratamiento_la_quita(robot):
    p = _granja(robot)
    ap = p.sis.apicultura
    ap.comprar_colmena()
    p.j.apicultura.enfermas = True
    p.dia += A.AJ.entero("dias_cosecha")
    miel = ap.recolectar()
    assert miel == round(A.AJ("miel_dia") * A.AJ.entero("dias_cosecha") * 0.5, 2)
    dinero = p.j.dinero
    assert ap.tratar_varroa() == 1
    assert not p.j.apicultura.enfermas and p.j.dinero == dinero - A.AJ.entero("tratamiento_precio")
    assert ap.tratar_varroa() == 0 and "sanas" in robot.dicho()


def test_los_elaborados_gastan_materia_prima_y_se_venden_en_la_cooperativa(robot):
    p = _granja(robot)
    ap = p.sis.apicultura
    ap.comprar_colmena()
    st = p.j.apicultura
    st.miel, st.cera = 10.0, 4.0
    velas = ap.receta("velas_cera")
    assert ap.elaborar(velas) == velas["sale"]
    assert st.cera == 2.0 and st.productos["velas_cera"] == velas["sale"]
    assert ap.elaborar(ap.receta("jabon_miel")) == 6
    assert st.miel == 7.0
    dinero = p.j.dinero
    cobro = ap.vender()
    assert cobro > 0 and p.j.dinero == dinero + cobro
    assert st.miel == 0.0 and st.cera == 0.0 and not st.productos
    assert ap.vender() == 0 and "nada" in robot.dicho()


def test_las_colmenas_sanan_suben_la_cosecha_del_huerto(robot):
    p = _granja(robot, dia=15)
    hu, ap = p.sis.huerto, p.sis.apicultura
    hu.sembrar(0, huerto.hortaliza("lechugas"))
    h = huerto.hortaliza("lechugas")
    for _ in range(int(h.get("dias", 5)) + 1):
        p.dia += 1
        p.lluvia = False
        hu._al_dia(p.dia)
        if not huerto.cultivo.lista(p.j.huerto.bancales[0], h, p.dia):
            hu.cuidar()
    assert huerto.cultivo.lista(p.j.huerto.bancales[0], h, p.dia), p.j.huerto.bancales[0]
    ap.comprar_colmena()
    p.j.apicultura.colmenas = 5                          # 10 % de polinización
    b = dict(p.j.huerto.bancales[0])
    base = huerto.cultivo.kilos(h, b.get("salud", 100), tope=100.0)
    hu.coger(0)
    assert p.j.huerto.cosecha["lechugas"] >= int(base)


def test_el_menu_de_la_granja_ofrece_las_colmenas(robot):
    p = _granja(robot)
    ap = p.sis.apicultura
    ops = ap.opciones_granja(Opcion)
    assert len(ops) == 1
    assert "colmenas" in ops[0].texto.lower()
    p.cfg["apicultura"] = "no"
    assert ap.opciones_granja(Opcion) == [] and not ap.si()