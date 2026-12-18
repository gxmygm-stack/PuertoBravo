"""Caza furtiva y mercado negro del campo (furtivismo.py).

Sin conexión y en servidor con la capacidad «delitos» encendida (sistema furtivismo en contenido_en_linea.json)
funcionan la caza furtiva, la venta de piezas, el matadero clandestino, la carne enferma y el tráfico de
medicamentos ilegales; todo el dinero pasa por contenido.ingreso(p, "bajos_fondos", ...). En servidor con la
capacidad apagada el módulo no responde ni mueve dinero.

Cubre: furtivismo, contenido_en_linea, menú del móvil."""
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
    p.j.dinero = 3000
    p.j.estrellas = 0
    return p


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_cazar_furtivo_vender_piezas_y_fallar_con_el_guarda(robot):
    p = _partida(robot)
    fu = p.sis.furtivismo
    fu._arma_lista = lambda: False
    assert "arma" in fu.cazar_furtivo()
    fu._arma_lista = lambda: True
    fu._ruido = lambda sal: _R(r=0.0, u=0.0)
    antes = p.j.dinero
    assert fu.cazar_furtivo() and p.j.furtivismo.furtivos == 1 and p.j.furtivismo.piezas == 1
    assert "Hoy ya has salido" in fu.cazar_furtivo()
    assert fu.vender_piezas() and p.j.dinero == antes + 180 and p.j.furtivismo.piezas == 0
    assert "No tienes" in fu.vender_piezas()
    p.dia += 1
    fu._ruido = lambda sal: _R(r=0.99, u=0.0)
    d = p.j.dinero
    assert "guarda" in fu.cazar_furtivo() and p.j.dinero == d - 200 and p.j.estrellas == 1


def test_matadero_carne_enferma_y_multas(robot):
    p = _partida(robot)
    fu = p.sis.furtivismo
    assert "No tienes" in fu.vender_carne_enferma()
    fu._ruido = lambda sal: _R(r=0.0, u=0.0)
    assert fu.deguello_clandestino() and p.j.furtivismo.mataderos == 1 and p.j.furtivismo.carne == 3
    assert "par de días" in fu.deguello_clandestino()
    fu._ruido = lambda sal: _R(r=0.99, u=0.0)
    antes = p.j.dinero
    assert fu.vender_carne_enferma(2) and p.j.dinero == antes + 130
    assert p.j.furtivismo.carne == 1 and p.j.furtivismo.carne_vendida == 2
    assert "Hoy ya" in fu.vender_carne_enferma(1)
    p.dia += 1
    fu._ruido = lambda sal: _R(r=0.0, u=0.0)
    d = p.j.dinero
    assert "denuncia" in fu.vender_carne_enferma(1)
    assert p.j.dinero == d + 65 - 280 and p.j.estrellas == 1


def test_medicamentos_ilegales_beneficio_espera_y_multas(robot):
    p = _partida(robot)
    fu = p.sis.furtivismo
    fu._ruido = lambda sal: _R(r=0.0, u=0.0)
    antes = p.j.dinero
    assert fu.traficar_medicamentos() and p.j.dinero == antes - 90 + 240
    assert p.j.furtivismo.medicamentos == 1 and p.j.furtivismo.beneficio == 240
    assert "tres días" in fu.traficar_medicamentos()
    p.dia += 3
    fu._ruido = lambda sal: _R(r=0.99, u=0.0)
    d = p.j.dinero
    assert "multa" in fu.traficar_medicamentos().lower() and p.j.dinero == d - 90 - 300
    assert p.j.estrellas == 1


def test_en_servidor_con_delitos_el_dinero_se_justifica(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "rol_completo")
    fu = p.sis.furtivismo
    assert contenido.permite(p, "furtivismo")
    fu._arma_lista = lambda: True
    fu._ruido = lambda sal: _R(r=0.0, u=0.0)
    fu.cazar_furtivo()
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    antes = p.j.dinero
    fu.vender_piezas()
    assert p.j.dinero == antes + 180 and vistos == [("bajos_fondos", 180)]
    assert int(p.sis.contenido._acum.get("bajos_fondos", [0, 0, 0])[0]) >= 180


def test_en_servidor_sin_delitos_no_se_juega_ni_se_paga(robot):
    p = _partida(robot)
    _servidor(p, "basico")
    fu = p.sis.furtivismo
    assert not contenido.permite(p, "furtivismo")
    assert not fu.si()
    fu._arma_lista = lambda: True
    assert fu.cazar_furtivo() == "" and fu.deguello_clandestino() == "" and fu.traficar_medicamentos() == ""
    assert p.j.dinero == 3000 and fu.opciones_movil(object) == []


def test_registro_en_contenido_y_en_el_movil():
    assert contenido.SISTEMAS["furtivismo"] == "delitos"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "furtivismo" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "furtivismo") == ""