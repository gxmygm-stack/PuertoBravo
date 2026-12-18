"""Delitos del campo y agroeconomía sucia (campo_crimen.py).

Sin conexión y en servidor con la capacidad «delitos» encendida (sistema campo_crimen en
contenido_en_linea.json) se pueden hacer los delitos del campo, la protección y el soborno dan impunidad
temporal y el dinero pasa por contenido.ingreso(p, "bajos_fondos", ...). En servidor con la capacidad
apagada el módulo no responde.

Cubre: campo_crimen, contenido_en_linea, parcela (químico prohibido)."""
import io
import json
import os

from juego import contenido, rutas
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
    p.reloj = 10 * 60
    p.j.dinero = 2000
    p.j.estrellas = 0
    p.j.salud = 100.0
    return p


def _servidor(p, perfil="rol_completo"):
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil(perfil), "economia": True}, "funciones": ["contenido"]}
    return p


def test_sin_conexion_cobrar_proteccion_y_espera_diaria(robot):
    p = _partida(robot)
    cc = p.sis.campo_crimen
    assert cc.si()
    cc._pelear = lambda clave, sal: True
    antes = p.j.dinero
    t = cc.cobrar_proteccion()
    assert t and p.j.dinero > antes and p.j.campo_crimen.proteccion == 1
    assert p.j.campo_crimen.sucio == int(p.j.dinero - antes)
    assert "mismo día" in cc.cobrar_proteccion()
    assert "protecciones" in cc.estado_txt()


def test_soborno_da_impunidad_y_evita_estrellas_y_multa(robot):
    p = _partida(robot)
    cc = p.sis.campo_crimen
    antes = p.j.dinero
    assert cc.sobornar_inspeccion() and p.j.dinero == antes - 200
    assert p.j.campo_crimen.sobornos == 1 and p.j.campo_crimen.protegido_hasta == p.dia + 7
    assert cc._protegido()
    cc._pelear = lambda clave, sal: False
    cc.cobrar_proteccion()
    assert p.j.estrellas == 0 and p.j.dinero >= antes - 200
    assert not cc._multa(300) and p.j.dinero >= antes - 200
    assert "mismo día" in cc.sobornar_inspeccion()


def test_seguro_requiere_granja_y_tiene_espera_semanal(robot):
    p = _partida(robot)
    cc = p.sis.campo_crimen
    assert "granja de Villaseca" in cc.fraude_seguro()
    p.j.mundo_vida.granja = True
    cc._ruido = lambda sal: type("R", (), {"random": staticmethod(lambda: 0.1), "uniform": staticmethod(lambda a, b: 50.0)})()
    t = cc.fraude_seguro()
    assert t and p.j.campo_crimen.seguros == 1 and p.j.dinero > 2000
    assert "siete días" in cc.fraude_seguro()


def test_quimico_prohibido_necesita_cosecha_y_engorda_la_parcela(robot):
    p = _partida(robot)
    cc = p.sis.campo_crimen
    assert "cosecha" in cc.quimico_prohibido()
    pa = p.parcela()
    pa.update(kg=100, kg_nombre="tomate", kg_precio=1.5)
    cc._ruido = lambda sal: type("R", (), {"random": staticmethod(lambda: 0.9), "uniform": staticmethod(lambda a, b: 0.0)})()
    t = cc.quimico_prohibido()
    assert t and pa["kg"] == 125 and p.j.campo_crimen.quimicos == 1


def test_ocupar_tierra_necesita_banda_y_si_falla_pierde_un_hombre(robot):
    p = _partida(robot)
    cc = p.sis.campo_crimen
    assert "dos hombres" in cc.ocupar_tierra()
    p.j.banda_gente = [{"baja": False}, {"baja": False}]
    cc._pelear = lambda clave, sal: False
    cc.ocupar_tierra()
    assert p.j.campo_crimen.tierras == 0 and sum(1 for g in p.j.banda_gente if g.get("baja")) == 1
    p.dia += 7
    p.j.banda_gente.append({"baja": False})
    cc._pelear = lambda clave, sal: True
    cc._ruido = lambda sal: type("R", (), {"random": staticmethod(lambda: 0.1), "uniform": staticmethod(lambda a, b: 10.0)})()
    assert cc.ocupar_tierra() and p.j.campo_crimen.tierras == 1 and p.j.campo_crimen.sucio > 0


def test_en_servidor_con_delitos_el_dinero_se_justifica(robot, monkeypatch):
    p = _partida(robot)
    _servidor(p, "rol_completo")
    cc = p.sis.campo_crimen
    assert contenido.permite(p, "campo_crimen")
    cc._pelear = lambda clave, sal: True
    vistos = []
    original = contenido.ingreso
    monkeypatch.setattr(contenido, "ingreso",
                        lambda jug, fuente, n, **kw: (vistos.append((fuente, n)), original(jug, fuente, n, **kw))[1])
    antes = p.j.dinero
    cc.cobrar_proteccion()
    cobrado = p.j.dinero - antes
    assert cobrado > 0 and vistos == [("bajos_fondos", int(cobrado))]
    assert int(p.sis.contenido._acum.get("bajos_fondos", [0, 0, 0])[0]) > 0


def test_en_servidor_sin_delitos_no_se_juega_ni_se_paga(robot):
    p = _partida(robot)
    _servidor(p, "basico")
    cc = p.sis.campo_crimen
    assert not contenido.permite(p, "campo_crimen")
    assert not cc.si()
    assert cc.cobrar_proteccion() == "" and p.j.dinero == 2000
    assert cc.sobornar_inspeccion() == "" and p.j.dinero == 2000
    assert cc.opciones_movil(object) == []


def test_registro_en_contenido_y_en_el_movil():
    assert contenido.SISTEMAS["campo_crimen"] == "delitos"
    d = _datos()
    sistemas = [s for e in d["contenido_en_linea"] for s in (e.get("sistemas") or ())]
    assert "campo_crimen" in sistemas
    assert contenido.fuera(type("P", (), {"en_servidor": False})(), "campo_crimen") == ""