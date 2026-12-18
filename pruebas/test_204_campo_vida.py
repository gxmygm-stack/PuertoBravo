"""Vida rural y comunidad del campo (campo_vida.py).

Sin conexión y en servidor con la capacidad «vida» encendida (sistema campo_vida en contenido_en_linea.json)
funcionan la casa rural con renta diaria, el perro pastor, el concurso, la fiesta, el rescate de fauna y las
ayudas; todo el dinero legal pasa por contenido.ingreso(p, "vida", ...). En servidor con la capacidad apagada
el módulo no responde ni mueve dinero.

Cubre: campo_vida, contenido_en_linea, menú del móvil."""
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
    p.j.dinero = 15000
    return p


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_compras_mejoras_y_renta_diaria(robot):
    p = _partida(robot)
    cv = p.sis.campo_vida
    antes = p.j.dinero
    assert cv.comprar_perro_pastor() and p.j.campo_vida.perro_pastor and p.j.dinero == antes - 220
    assert "Ya tienes" in cv.comprar_perro_pastor()
    assert cv.mejorar_casa_rural() and p.j.campo_vida.casa_rural == 1 and p.j.dinero == antes - 220 - 800
    assert cv.renta_diaria() == 70
    p.j.campo_vida.coop_fama = 12
    assert cv.renta_diaria() == 75
    d = p.j.dinero
    cv._al_dia()
    assert p.j.dinero == d + 75
    assert cv.mejorar_casa_rural() and cv.mejorar_casa_rural()
    assert "máximo" in cv.mejorar_casa_rural()


def test_concurso_gana_y_espera_semanal(robot):
    p = _partida(robot)
    cv = p.sis.campo_vida
    cv._ruido = lambda sal: _R(r=0.0, u=100.0)
    antes = p.j.dinero
    t = cv.presentarse_concurso()
    assert t and p.j.campo_vida.concursos == 1 and p.j.dinero == antes + 400
    assert p.j.campo_vida.fama == 2 and p.j.campo_vida.coop_fama == 3
    assert "siete días" in cv.presentarse_concurso()
    p.dia += 7
    cv._ruido = lambda sal: _R(r=0.99, u=0.0)
    d = p.j.dinero
    assert "jurado no ve" in cv.presentarse_concurso() and p.j.dinero == d


def test_fiesta_cuesta_dinero_y_sube_fama(robot):
    p = _partida(robot)
    cv = p.sis.campo_vida
    cv._ruido = lambda sal: _R(r=0.0, u=0.0)
    antes = p.j.dinero
    t = cv.celebrar_fiesta()
    assert t and p.j.dinero == antes - 120 + 220 and p.j.campo_vida.fiestas == 1
    assert p.j.campo_vida.fama == 1 and p.j.campo_vida.coop_fama == 2
    assert "dos semanas" in cv.celebrar_fiesta()


def test_rescate_y_ayuda_con_sus_esperas(robot):
    p = _partida(robot)
    cv = p.sis.campo_vida
    cv._ruido = lambda sal: _R(r=0.0, u=10.0)
    antes = p.j.dinero
    assert cv.rescatar_fauna() and p.j.dinero == antes + 150
    assert p.j.campo_vida.rescates == 1 and p.j.campo_vida.coop_fama == 2
    assert "mañana" in cv.rescatar_fauna()
    d = p.j.dinero
    assert cv.ayuda_catastrofe() and p.j.dinero == d - 150
    assert p.j.campo_vida.ayudas == 1 and p.j.campo_vida.fama == 3 and p.j.campo_vida.coop_fama == 6
    assert "esta semana" in cv.ayuda_catastrofe()


def test_en_servidor_con_vida_renta_y_premios_se_justifican(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "rol_completo")
    cv = p.sis.campo_vida
    assert contenido.permite(p, "campo_vida")
    p.j.campo_vida.casa_rural = 1
    p.j.campo_vida.coop_fama = 12
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    cv._al_dia()
    assert vistos == [("vida", 75)]
    assert int(p.sis.contenido._acum.get("vida", [0, 0, 0])[0]) == 75
    cv._ruido = lambda sal: _R(r=0.0, u=0.0)
    cv.presentarse_concurso()
    assert vistos[-1] == ("vida", 300)
    assert int(p.sis.contenido._acum.get("vida", [0, 0, 0])[0]) == 375


def test_en_servidor_sin_vida_no_se_juega_ni_se_paga(robot):
    p = _partida(robot)
    _servidor(p, "basico")
    cv = p.sis.campo_vida
    assert not contenido.permite(p, "campo_vida")
    assert not cv.si()
    assert cv.comprar_perro_pastor() == "" and cv.mejorar_casa_rural() == "" and p.j.dinero == 15000
    assert cv._al_dia() is None and p.j.dinero == 15000
    assert cv.presentarse_concurso() == "" and cv.celebrar_fiesta() == ""
    assert cv.opciones_movil(object) == []


def test_registro_en_contenido_y_en_el_movil():
    assert contenido.SISTEMAS["campo_vida"] == "vida"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "campo_vida" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "campo_vida") == ""