"""Pruebas unitarias de expedicion_equipo (roles, carga, moral, raciones, órdenes, suministros y reparto)."""
import copy
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_equipo
from juego.estado_expedicion_equipo import EstadoExpedicionEquipo


def _partida_falsa(dinero=400, **extra):
    mensajes = []
    pagos = []
    ingresos = []
    j = SimpleNamespace(expedicion_equipo=EstadoExpedicionEquipo(), dinero=dinero, banda_gente=[], perro="")
    for k, v in extra.items():
        setattr(j, k, v)
    p = SimpleNamespace(
        j=j,
        cfg={'expedicion_equipo': True},
        decir=lambda msg: mensajes.append(msg),
        pagar=lambda n: (pagos.append(n) or True) and _descontar(j, n),
        dar_dinero=lambda n: (ingresos.append(n), setattr(j, "dinero", j.dinero + n))[1] and None,
        pasar_horas=lambda h: None,
    )
    return p, mensajes


def _descontar(j, n):
    if j.dinero < n:
        return False
    j.dinero -= n
    return True


def test_reclutamiento_carga_ordenes_y_raciones():
    p, _ = _partida_falsa()
    assert expedicion_equipo.reclutar_miembro(p, "Eva", "reconocimiento", 10) is True
    assert expedicion_equipo.reclutar_miembro(p, "Leo", "carga", 15) is True
    assert p.j.dinero == 400 - 60 - 48
    assert expedicion_equipo.capacidad_carga(p) == 70
    assert expedicion_equipo.cargar_peso(p, 50) is True
    assert expedicion_equipo.cargar_peso(p, 30) is False
    assert expedicion_equipo.descargar_peso(p, 20) is True
    assert expedicion_equipo.dar_orden(p, "explorar") is True
    assert expedicion_equipo.bonos_equipo(p)["bono_exploracion"] == 25
    assert expedicion_equipo.reparto_neto(p, 1000) == 750

    p.j.expedicion_equipo.raciones = 0
    assert expedicion_equipo.consumir_racion(p) is False
    assert p.j.expedicion_equipo.moral_media == 70
    assert contenido.SISTEMAS.get("expedicion_equipo") == "delitos"


def test_rol_y_orden_personalizados_por_mod():
    p, _ = _partida_falsa()
    assert expedicion_equipo.reclutar_miembro(p, "Sora", "cartografia_mod", 5) is True
    assert expedicion_equipo.dar_orden(p, "vigilar_mod") is True
    assert expedicion_equipo.bonos_equipo(p)["bono_exploracion"] == 0


def test_configurar_catalogos_de_datos_y_mods():
    datos = {
        "expedicion_equipo": [{"id": "general", "salario_base": 100, "carga_inicial": 10}],
        "roles_expedicion": [{"id": "sabueso", "nombre": "Sabueso", "salario_pct": 200, "parte_pct": 5, "bono_exploracion": 30},
                             {"id": "lider", "nombre": "Jefe", "salario_pct": 150, "parte_pct": 20, "bono_moral": 12}],
        "ordenes_expedicion": [{"id": "acechar", "nombre": "Acechar", "moral_dia": -2, "bono_combate": 25}],
        "suministros_expedicion": [{"id": "antidoto", "nombre": "Antídoto", "precio": 30, "tipo": "curacion", "efecto": 50}],
    }
    try:
        expedicion_equipo.configurar(datos)
        assert expedicion_equipo.AJ.entero("salario_base") == 100
        assert "reconocimiento" in expedicion_equipo.ROLES  # los de serie siguen si no se redefinen
        assert expedicion_equipo.ROLES["lider"]["nombre"] == "Jefe"
        assert expedicion_equipo.ROLES["sabueso"]["parte_pct"] == 5
        assert expedicion_equipo.ORDENES["acechar"]["bono_combate"] == 25
        assert expedicion_equipo.SUMINISTROS["antidoto"]["precio"] == 30
        assert "botiquin" in expedicion_equipo.SUMINISTROS
        p, _ = _partida_falsa(dinero=1000)
        assert expedicion_equipo.reclutar_miembro(p, "Nuria", "sabueso") is True
        assert p.j.dinero == 800
        assert expedicion_equipo.dar_orden(p, "acechar") is True
        assert expedicion_equipo.bonos_equipo(p)["bono_combate"] == 25
        assert expedicion_equipo.comprar_suministro(p, "antidoto", 2) is True
        assert p.j.expedicion_equipo.suministros["antidoto"] == 2
        assert p.j.dinero == 740
    finally:
        expedicion_equipo.configurar(copy.deepcopy({}))


def test_suministros_curacion_y_raciones():
    p, _ = _partida_falsa(dinero=500)
    assert expedicion_equipo.reclutar_miembro(p, "Ana", "medico") is True
    m = p.j.expedicion_equipo.miembros[0]
    m["herido"] = True
    assert expedicion_equipo.usar_suministro(p, "botiquin") is False
    assert expedicion_equipo.comprar_suministro(p, "botiquin") is True
    assert expedicion_equipo.comprar_racion(p, 2) is True
    r0 = p.j.expedicion_equipo.raciones
    assert expedicion_equipo.usar_suministro(p, "botiquin") is True
    assert m["herido"] is False
    assert p.j.expedicion_equipo.suministros["botiquin"] == 0
    assert p.j.expedicion_equipo.raciones == r0 + 0  # las raciones van a su contador
    assert p.j.dinero == 500 - 69 - 45 - 24


def test_repartir_botin_ingresa_y_audita(monkeypatch):
    p, _ = _partida_falsa(dinero=0)
    llamadas = []
    monkeypatch.setattr(contenido, "ingreso", lambda jug, fuente, n, **kw: llamadas.append((fuente, n, kw)) or True)
    p.j.dinero = 0
    assert expedicion_equipo.reclutar_miembro(p, "Eva", "reconocimiento", 10) is False  # sin dinero no se contrata
    p.j.dinero = 100
    assert expedicion_equipo.reclutar_miembro(p, "Eva", "reconocimiento", 20) is True
    p.j.dinero = 0
    neto = expedicion_equipo.repartir_botin(p, 500)
    assert neto == 400
    assert p.j.dinero == 400
    assert p.j.expedicion_equipo.botin_repartido == 500
    assert llamadas and llamadas[0][0] == "bajos_fondos" and llamadas[0][1] == 400


def test_integrar_banda_perro_y_despedir():
    p, _ = _partida_falsa(dinero=100, banda_gente=[{"id": "g1", "n": "Tito", "lealtad": 70}], perro="Rex")
    assert expedicion_equipo.integrar_gente_banda(p, "g1", "combate", 5) is True
    assert p.j.banda_gente[0]["en_expedicion"] is True
    assert expedicion_equipo.integrar_gente_banda(p, "g1", "combate") is False
    assert expedicion_equipo.incorporar_perro(p) is True
    assert expedicion_equipo.incorporar_perro(p) is False
    assert expedicion_equipo.bonos_equipo(p)["bono_exploracion"] == 25
    assert expedicion_equipo.capacidad_carga(p) == 20 + 15 + 15
    assert expedicion_equipo.despedir_miembro(p, "b_g1") is True
    assert p.j.banda_gente[0]["en_expedicion"] is False
    assert expedicion_equipo.despedir_miembro(p, "perro") is True
    assert len(p.j.expedicion_equipo.miembros) == 0


def test_avanzar_dia_paga_nomina_y_aplica_orden():
    p, mensajes = _partida_falsa(dinero=200)
    assert expedicion_equipo.reclutar_miembro(p, "Eva", "reconocimiento", 10) is True
    dinero_tras_alta = p.j.dinero
    assert expedicion_equipo.dar_orden(p, "esperar") is True
    raciones = p.j.expedicion_equipo.raciones
    assert expedicion_equipo.avanzar_dia(p) is True
    assert p.j.expedicion_equipo.raciones == raciones - 1
    assert p.j.dinero == dinero_tras_alta - 6  # 10 % de 60
    assert p.j.expedicion_equipo.moral_media == 82
    assert p.j.expedicion_equipo.stats["dias"] == 1
    p.j.dinero = 0
    p.j.expedicion_equipo.raciones = 2
    assert expedicion_equipo.avanzar_dia(p) is False  # sin dinero para la nómina se avisa y cae la moral
    assert p.j.expedicion_equipo.moral_media == 69  # 82 del primer día, −15 de nómina, +2 de esperar


def test_menu_y_opciones_de_lugar():
    class AppFalsa:
        def __init__(self):
            self.abiertos = []

        def abrir(self, m):
            self.abiertos.append(m)

    p, _ = _partida_falsa(dinero=500)
    app = AppFalsa()
    p.app = app
    m = expedicion_equipo.menu_equipo(p)
    assert m is not None and app.abiertos == [m]
    assert m.opciones and all(op.ayuda for op in m.opciones)
    p.en_servidor = False
    sub = expedicion_equipo.ExpedicionEquipo(p)
    lugar = SimpleNamespace(id="cementerio", tipo="monumento")
    assert sub.opciones_lugar(lugar)
    assert sub.opciones_lugar(SimpleNamespace(id="panaderia", tipo="tienda")) == []