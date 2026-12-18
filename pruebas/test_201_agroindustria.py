"""Agroindustria del campo: obrador, puesto de mercado y venta (agroindustria.py).

Sin conexión y en un servidor con la capacidad «negocios» encendida (sistema agroindustria en
contenido_en_linea.json) se compra crudo, se elabora, se mejora el obrador y el puesto y se vende con su cupo
diario pasando la venta por contenido.ingreso(p, "negocios", ...). En un servidor con la capacidad apagada
el módulo no responde y no mueve dinero.

Cubre: agroindustria, contenido_en_linea, menús del móvil."""
import io
import json
import os

from juego import agroindustria as AI, config, contenido, rutas
from servidor import contenido as SC

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _datos():
    with io.open(os.path.join(rutas.DATOS, "contenido_en_linea.json"), encoding="utf-8") as f:
        return json.load(f)


def _perfil(nombre):
    m = SC.matriz_de({"perfil_contenido": nombre})
    return {"v": 1, "perfil": nombre, "nivel": SC.nivel_de(m), "sis": m, "limites": {}}


def _partida(robot):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    p.lluvia = False
    p.dia = 20
    p.j.dinero = 20000
    return p


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_sin_conexion_se_compra_elabora_y_vende(robot):
    p = _partida(robot)
    ag = p.sis.agroindustria
    assert ag.si()
    assert ag.comprar_crudo("trigo", 2) and p.j.agroindustria.crudo["trigo"] == 20
    assert ag.elaborar("harina") and p.j.agroindustria.producto["harina"] == 8
    assert p.j.agroindustria.crudo["trigo"] == 8
    dinero = p.j.dinero
    assert ag.vender("harina", 3) and p.j.dinero > dinero and p.j.agroindustria.producto["harina"] == 5


def test_el_obrador_y_el_puesto_mejoran_la_produccion_y_el_precio(robot):
    p = _partida(robot)
    ag = p.sis.agroindustria
    ag.comprar_crudo("leche", 2)
    base = ag.unidades_lote(next(r for r in AI.RECETAS if r["id"] == "queso"))
    assert ag.mejorar_obrador() and p.j.agroindustria.obrador == 1
    assert ag.unidades_lote(next(r for r in AI.RECETAS if r["id"] == "queso")) > base
    p0 = ag.precio_hoy("queso")
    assert ag.mejorar_puesto() and p.j.agroindustria.puesto == 1
    assert ag.precio_hoy("queso") > p0
    assert ag.mejorar_puesto() and ag.mejorar_puesto()
    assert ag.mejorar_puesto() and "máximo" in ag.mejorar_puesto()


def test_el_puesto_tiene_cupo_diario_y_se_renueva_al_dia_siguiente(robot):
    p = _partida(robot)
    ag = p.sis.agroindustria
    ag.comprar_crudo("uva", 7)
    for _ in range(4):
        ag.elaborar("vino")
    assert p.j.agroindustria.producto["vino"] == 24
    assert ag.vender_todo()
    assert p.j.agroindustria.producto["vino"] == 24 - 4                  # nivel 0: 4 unidades de demanda
    assert "mañana" in ag.vender_todo()
    p.dia += 1
    assert ag.vender_todo() and p.j.agroindustria.producto["vino"] == 24 - 8


def test_en_servidor_con_negocios_la_venta_se_justifica(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "rol_completo")
    ag = p.sis.agroindustria
    assert contenido.permite(p, "agroindustria")
    assert ag.comprar_crudo("aceituna", 2) and ag.elaborar("aceite")
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    dinero = p.j.dinero
    assert ag.vender_todo()
    cobrado = round(p.j.dinero - dinero, 2)
    assert cobrado > 0 and vistos == [("negocios", cobrado)]
    assert int(p.sis.contenido._acum.get("negocios", [0, 0, 0])[0]) == int(cobrado)


def test_en_servidor_sin_negocios_no_se_juega_ni_se_paga(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "basico")
    ag = p.sis.agroindustria
    assert not contenido.permite(p, "agroindustria")
    assert not ag.si()
    assert ag.comprar_crudo("trigo") == "" and p.j.dinero == 20000
    assert ag.opciones_movil(object) == []
    vistos = []
    monkeypatch.setattr(contenido, "ingreso", lambda *a, **k: vistos.append(a) or False)
    assert ag.vender_todo() == "" and vistos == []


def test_registro_en_contenido_y_en_el_movil():
    assert contenido.SISTEMAS["agroindustria"] == "negocios"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "agroindustria" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "agroindustria") == ""