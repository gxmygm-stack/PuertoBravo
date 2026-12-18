"""Sanidad de los cultivos: fertilidad, rotación, plagas y buenas prácticas (sanidad_cultivos.py).

Sin conexión y en servidor con la capacidad «vida» encendida (sistema sanidad_cultivos en
contenido_en_linea.json) funcionan la rotación al sembrar, el abono verde, los análisis, la inspección y los
tratamientos de plagas y la ayuda de buenas prácticas, que pasa por contenido.ingreso(p, "vida", ...). En
servidor con la capacidad apagada el módulo no responde ni mueve dinero.

Cubre: sanidad_cultivos, contenido_en_linea, sembrar en la parcela (trabajos_mundo)."""
import io
import json
import os

from juego import contenido, rutas, trabajos_mundo as TM
from servidor import contenido as SC

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _R:
    def __init__(self, r=0.5, u=0.0):
        self._r, self._u = r, u

    def random(self):
        return self._r

    def uniform(self, a, b):
        return self._u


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
    p.dia = 15
    p.reloj = 10 * 60
    p.j.dinero = 5000
    return p


def _campo():
    return next(c for c in TM.CAMPOS if c["id"] == "villaseca")


def _parcela(p):
    if not p.parcela_tiene():
        p.parcela_alquilar(_campo())
    return p.parcela()


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_rotacion_sube_y_repetir_cultivo_agota_el_suelo(robot):
    p = _partida(robot)
    sc = p.sis.sanidad_cultivos
    pa = _parcela(p)
    tomate = next(c for c in TM.CULTIVOS if c["id"] == "tomate")
    assert p.parcela_sembrar(tomate) is None and pa["cultivo"] == "tomate"
    assert p.j.sanidad_cultivos.ultimo_cultivo == "tomate" and p.j.sanidad_cultivos.fertilidad == 60
    pa["cultivo"] = None
    sc.al_sembrar({"id": "trigo"})
    assert p.j.sanidad_cultivos.rotaciones == 1 and p.j.sanidad_cultivos.fertilidad == 66
    sc.al_sembrar({"id": "trigo"})
    assert p.j.sanidad_cultivos.fertilidad == 56


def test_abono_verde_y_analisis_semanal(robot):
    p = _partida(robot)
    sc = p.sis.sanidad_cultivos
    _parcela(p)
    d0 = p.j.dinero
    assert sc.abonar_verde() and p.j.sanidad_cultivos.fertilidad == 72 and p.j.sanidad_cultivos.abono_verde == 1
    assert p.j.dinero == d0 - 35
    assert "días" in sc.abonar_verde()
    d = p.j.dinero
    t = sc.analizar_suelo()
    assert t and "fertilidad 72" in t and p.j.dinero == d - 40 and p.j.sanidad_cultivos.analisis == 1
    assert "siete días" in sc.analizar_suelo()


def test_inspeccion_plaga_y_tratamientos(robot):
    p = _partida(robot)
    sc = p.sis.sanidad_cultivos
    pa = _parcela(p)
    tomate = next(c for c in TM.CULTIVOS if c["id"] == "tomate")
    p.parcela_sembrar(tomate)
    sc._ruido = lambda sal: _R(r=0.0)
    assert "plaga" in sc.inspeccionar_cultivo() and p.j.sanidad_cultivos.plaga == 1
    assert "mañana" in sc.inspeccionar_cultivo()
    antes = p.j.sanidad_cultivos.fertilidad
    assert "ecológico" in sc.tratar_plaga_ecologico() and p.j.sanidad_cultivos.plaga == 0
    assert p.j.sanidad_cultivos.fertilidad == antes + 2 and p.j.sanidad_cultivos.plagas_curadas == 1
    assert "ninguna plaga" in sc.tratar_plaga_quimico()
    p.j.sanidad_cultivos.plaga = 1
    antes = p.j.sanidad_cultivos.fertilidad
    assert "químico" in sc.tratar_plaga_quimico().lower() and p.j.sanidad_cultivos.plaga == 0
    assert p.j.sanidad_cultivos.fertilidad == antes - 6 and pa["cultivo"] == "tomate"


def test_ayuda_de_buenas_practicas_exige_suelo_sano(robot):
    p = _partida(robot)
    sc = p.sis.sanidad_cultivos
    _parcela(p)
    p.j.sanidad_cultivos.fertilidad = 60
    assert "fertilidad de 70" in sc.subvencion_buenas_practicas()
    p.j.sanidad_cultivos.fertilidad = 70
    antes = p.j.dinero
    assert sc.subvencion_buenas_practicas() and p.j.dinero == antes + 180
    assert p.j.sanidad_cultivos.subvenciones == 1
    assert "siete días" in sc.subvencion_buenas_practicas()


def test_en_servidor_con_vida_la_ayuda_se_justifica(robot, monkeypatch):
    p = _partida(robot)
    _parcela(p)
    _servidor(p, "rol_completo")
    sc = p.sis.sanidad_cultivos
    assert contenido.permite(p, "sanidad_cultivos")
    p.j.sanidad_cultivos.fertilidad = 80
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    assert sc.subvencion_buenas_practicas()
    assert vistos == [("vida", 180)]
    assert int(p.sis.contenido._acum.get("vida", [0, 0, 0])[0]) == 180
    sc.al_sembrar({"id": "trigo"})
    assert p.j.sanidad_cultivos.ultimo_cultivo == "trigo"


def test_en_servidor_sin_vida_no_se_juega_ni_se_paga(robot):
    p = _partida(robot)
    _servidor(p, "basico")
    sc = p.sis.sanidad_cultivos
    assert not contenido.permite(p, "sanidad_cultivos")
    assert not sc.si()
    assert sc.abonar_verde() == "" and sc.analizar_suelo() == "" and sc.subvencion_buenas_practicas() == ""
    assert p.j.dinero == 5000 and p.j.sanidad_cultivos.fertilidad == 60
    sc.al_sembrar({"id": "trigo"})
    assert p.j.sanidad_cultivos.fertilidad == 60 and p.j.sanidad_cultivos.ultimo_cultivo == ""
    assert sc.opciones_movil(object) == []


def test_registro_en_contenido():
    assert contenido.SISTEMAS["sanidad_cultivos"] == "vida"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "sanidad_cultivos" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "sanidad_cultivos") == ""