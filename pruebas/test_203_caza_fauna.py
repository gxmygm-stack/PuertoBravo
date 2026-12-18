"""Caza mayor del campo: jefes, lobos, rebaño, perro, caballo y trofeos (caza_fauna.py).

Sin conexión y en servidor con la capacidad «vida» encendida (sistema caza_fauna en contenido_en_linea.json)
funcionan las compras, el pastoreo con lobadas, las batidas, la caza de jefes y el montaje de trofeos; todo el
dinero legal pasa por contenido.ingreso(p, "vida", ...). En servidor con la capacidad apagada el módulo no responde.

Cubre: caza_fauna, contenido_en_linea, menú del móvil."""
import io
import json
import os

from juego import contenido, rutas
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
    p.dia = 20
    p.reloj = 10 * 60
    p.j.dinero = 5000
    p.j.salud = 100.0
    p.j.hab["punteria"] = 60.0
    return p


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_compras_de_perro_caballo_y_ovejas(robot):
    p = _partida(robot)
    cf = p.sis.caza_fauna
    antes = p.j.dinero
    assert cf.comprar_perro() and p.j.caza_fauna.perro and p.j.dinero == antes - 250
    assert "Ya tienes" in cf.comprar_perro()
    assert cf.comprar_caballo() and p.j.caza_fauna.caballo and p.j.dinero == antes - 900
    assert cf.comprar_oveja(3) and p.j.caza_fauna.rebanio == 3 and p.j.dinero == antes - 900 - 210
    assert "rebaño de 3" in cf.estado_txt()


def test_pastoreo_tranquilo_y_espera_diaria(robot):
    p = _partida(robot)
    cf = p.sis.caza_fauna
    cf.comprar_oveja(4)
    cf._ruido = lambda sal: _R(r=0.9)
    antes = p.j.dinero
    t = cf.pastorear()
    assert t and p.j.caza_fauna.pastoreos == 1 and p.j.dinero == antes + 10
    assert "mañana" in cf.pastorear() and p.j.caza_fauna.pastoreos == 1


def test_lobada_ganada_cobra_recompensa_y_si_pierde_pierde_ovejas(robot):
    p = _partida(robot)
    cf = p.sis.caza_fauna
    cf.comprar_oveja(4)
    cf._ruido = lambda sal: _R(r=0.05, u=0.0)
    cf._pelear = lambda rival, sal, base=0.35: True
    antes = p.j.dinero
    t = cf.pastorear()
    assert "lobada" in t and p.j.caza_fauna.lobos == 1 and p.j.dinero == antes + 10 + 150
    p.dia += 1
    cf._pelear = lambda rival, sal, base=0.35: False
    t = cf.pastorear()
    assert "pierdes" in t and p.j.caza_fauna.rebanio == 3 and p.j.salud < 100.0 and p.j.lesion


def test_jefes_exigen_arma_y_punteria_y_dejan_trofeo(robot):
    p = _partida(robot)
    cf = p.sis.caza_fauna
    cf._arma_lista = lambda: False
    assert "arma" in cf.cazar_jefe("jabali_rey")
    cf._arma_lista = lambda: True
    p.j.hab["punteria"] = 5.0
    assert "puntería" in cf.cazar_jefe("jabali_rey")
    p.j.hab["punteria"] = 60.0
    cf._pelear = lambda rival, sal, base=0.35: True
    cf._ruido = lambda sal: _R(r=0.5, u=0.0)
    antes = p.j.dinero
    t = cf.cazar_jefe("jabali_rey")
    assert "jabalí rey" in t and p.j.dinero == antes + 900
    assert p.j.caza_fauna.trofeos["jabali_rey"] == 1 and p.j.caza_fauna.fama == 3
    assert "dos semanas" in cf.cazar_jefe("jabali_rey")
    assert cf.montar_trofeo("jabali_rey") and p.j.caza_fauna.montados == 1
    assert p.j.caza_fauna.trofeos["jabali_rey"] == 0 and p.j.dinero == antes + 900 - 120


def test_batidas_y_lobos(robot):
    p = _partida(robot)
    cf = p.sis.caza_fauna
    assert "perro" in cf.batida_perro()
    cf.comprar_perro()
    cf._pelear = lambda rival, sal, base=0.35: True
    cf._ruido = lambda sal: _R(r=0.1, u=50.0)
    antes = p.j.dinero
    assert cf.batir_lobos() and p.j.caza_fauna.lobos == 1 and p.j.dinero == antes + 240
    assert "hoy" in cf.batir_lobos().lower()
    assert cf.batida_perro() and p.j.dinero == antes + 240 + 190


def test_en_servidor_con_vida_el_dinero_se_justifica(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "rol_completo")
    cf = p.sis.caza_fauna
    assert contenido.permite(p, "caza_fauna")
    cf._arma_lista = lambda: True
    cf._pelear = lambda rival, sal, base=0.35: True
    cf._ruido = lambda sal: _R(r=0.5, u=0.0)
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    antes = p.j.dinero
    cf.cazar_jefe("jabali_rey")
    cobrado = p.j.dinero - antes
    assert cobrado == 900 and vistos == [("vida", 900)]
    assert int(p.sis.contenido._acum.get("vida", [0, 0, 0])[0]) == 900


def test_en_servidor_sin_vida_no_se_juega_ni_se_paga(robot):
    p = _partida(robot)
    _servidor(p, "basico")
    cf = p.sis.caza_fauna
    assert not contenido.permite(p, "caza_fauna")
    assert not cf.si()
    cf._arma_lista = lambda: True
    assert cf.cazar_jefe("jabali_rey") == "" and p.j.dinero == 5000
    assert cf.pastorear() == "" and cf.comprar_perro() == "" and p.j.dinero == 5000
    assert cf.opciones_movil(object) == []


def test_registro_en_contenido_y_en_el_movil():
    assert contenido.SISTEMAS["caza_fauna"] == "vida"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "caza_fauna" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "caza_fauna") == ""