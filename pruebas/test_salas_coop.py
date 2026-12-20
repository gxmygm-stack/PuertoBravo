"""Pruebas unitarias de servidor/salas_coop.py (salas 2-4 jugadores y tablón de encargos)."""
import os

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from servidor.salas_coop import GestorSalasCoop


def test_salas_coop_y_reparto():
    from juego import enlinea
    from servidor import nucleo
    assert "coop" in nucleo.FUNCIONES and "coop" in enlinea.SABE      # el saludo lo anuncia y el juego lo entiende
    g = GestorSalasCoop(max_por_sala=3)
    sid = g.crear_sala("ana", "expedicion", max_jugadores=2)
    assert g.unirse(sid, "luis") is True
    assert g.unirse(sid, "marta") is False  # capacidad llena
    assert g.todos_listos(sid) is False
    g.marcar_listo(sid, "ana", True)
    g.marcar_listo(sid, "luis", True)
    assert g.todos_listos(sid) is True
    assert g.actualizar_estado(sid, "sala", "camara_central") is True
    reparto = g.repartir_botin(sid, 101)
    assert reparto == {"ana": 51, "luis": 50}


def test_tablon_encargos_entre_jugadores():
    g = GestorSalasCoop()
    eid = g.publicar_encargo("ana", "Entrega urgente", 150)
    assert g.aceptar_encargo(eid, "ana") is False
    assert g.aceptar_encargo(eid, "luis") is True
    assert g.completar_encargo(eid, "otro") == 0
    assert g.completar_encargo(eid, "luis") == 150


def test_traspaso_lider_cierre_y_anti_doble_recompensa():
    g = GestorSalasCoop()
    sid = g.crear_sala("ana", "coop")
    g.unirse(sid, "luis")
    assert g.salir(sid, "ana") is True
    assert g.salas[sid]["lider"] == "luis"
    assert g.salir(sid, "luis") is True
    assert g.salas[sid]["activa"] is False
    assert g.repartir_botin(sid, 100) == {}

    eid = g.publicar_encargo("ana", "Ruta", 80)
    assert g.aceptar_encargo(eid, "luis") is True
    assert g.completar_encargo(eid, "luis") == 80
    assert g.completar_encargo(eid, "luis") == 0


def test_lider_vacio_y_listar_encargos():
    g = GestorSalasCoop()
    assert g.crear_sala("") == ""
    eid = g.publicar_encargo("ana", "Mapa", 50)
    assert [e["id"] for e in g.listar_encargos_abiertos()] == [eid]
    g.aceptar_encargo(eid, "luis")
    assert g.listar_encargos_abiertos() == []


def test_validacion_persistencia_y_salida_masiva():
    from servidor.salas_coop import GestorSalasCoop as G
    g = G(max_por_sala=99)
    assert g.max_por_sala == 4
    sid = g.crear_sala("ana", "expedicion", max_jugadores=7)
    assert g.salas[sid]["max"] == 4
    assert g.unirse(sid, "luis") is True
    g.marcar_listo(sid, "luis")
    g.actualizar_estado(sid, "x", {"no": "vale como objeto"})
    assert isinstance(g.salas[sid]["estado"]["x"], str)
    assert g.publicar_encargo("ana", "  ", 10) == ""
    assert g.publicar_encargo("ana", "Ruta", 0) == ""
    eid = g.publicar_encargo("ana", "Ruta", 90)
    assert eid and g.aceptar_encargo(eid, "luis")
    assert g.sala_de("luis") == sid
    datos = g.a_dicc()
    h = G()
    assert h.cargar(datos) is True
    assert h.sala_de("luis") == sid and h.salas[sid]["lider"] == "ana"
    assert h.encargos[eid]["aceptado_por"] == "luis" and h.encargos[eid]["recompensa"] == 90
    sid2 = h.crear_sala("marta")
    assert sid2 == "coop-0002" and h.crear_sala("otro") == "coop-0003"
    assert h.cargar("no es un diccionario") is False
    assert h.salir_de_todo("luis") == [sid]
    assert h.salas[sid]["activa"] is True
    assert h.salir_de_todo("ana") == [sid]
    assert h.salas[sid]["activa"] is False


class _J:
    """Jugador mínimo para probar los mensajes coop del servidor sin abrir sockets."""

    def __init__(self, ident, nombre, dinero=2000):
        self.id = ident
        self.nombre = nombre
        self.dentro = True
        self.bot = False
        self.cuenta = None
        self.dinero = dinero
        self.saldo = dinero
        self.cobros = []
        self.t_cobros = 0.0
        self.fiado = []
        self.margen = 0.0
        self.limites = None


def _servidor_coop(tmp_path):
    from servidor import nucleo
    from test_servidor import mundo
    srv = nucleo.Servidor({"datos": str(tmp_path), "puerto": 0, "cifrado": "no", "personajes": 0}, mundo())
    enviados = []
    srv._enviar = lambda j, m, *a: enviados.append((j.nombre, dict(m)))
    srv._a_todos = lambda m, **k: enviados.append(("*", dict(m)))
    return srv, enviados


def test_servidor_atiente_salas_encargos_pago_y_desconexion(tmp_path):
    srv, enviados = _servidor_coop(tmp_path)
    ana, luis = _J(1, "Ana"), _J(2, "Luis", 1500)
    srv.jugadores[1], srv.jugadores[2] = ana, luis
    srv._m_coop(ana, {"que": "crear", "actividad": "expedicion", "max": 2})
    sid = srv.salas_coop.sala_de("Ana")
    assert sid and srv.salas_coop.salas[sid]["max"] == 2
    srv._m_coop(luis, {"que": "unir", "sala": sid})
    srv._m_coop(luis, {"que": "mover", "clave": "camara", "valor": "central"})
    srv._m_coop(luis, {"que": "listo", "listo": True})
    srv._m_coop(ana, {"que": "listo", "listo": True})
    assert srv.salas_coop.todos_listos(sid) is True
    assert srv.salas_coop.salas[sid]["estado"]["camara"] == "central"
    srv._m_coop(ana, {"que": "repartir", "total": 101})
    assert any(m.get("ev") == "reparto" and m.get("reparto") == {"Ana": 51, "Luis": 50} for _, m in enviados)

    srv._m_coop(ana, {"que": "publicar", "descripcion": "Cubrir la caja", "recompensa": 150})
    eid = next(iter(srv.salas_coop.encargos))
    assert ana.dinero == 1850 and srv.salas_coop.encargos[eid]["autor"] == "Ana"
    srv._m_coop(ana, {"que": "aceptar", "encargo": eid})
    assert srv.salas_coop.encargos[eid]["aceptado_por"] == ""
    srv._m_coop(luis, {"que": "aceptar", "encargo": eid})
    assert srv.salas_coop.encargos[eid]["aceptado_por"] == "Luis"
    srv._m_coop(luis, {"que": "completar", "encargo": eid})
    assert luis.dinero == 1650 and luis.saldo == 1650
    pagos = [m for n, m in enviados if n == "Luis" and m.get("ev") == "pago"]
    assert pagos == [{"t": "coop", "ev": "pago", "n": 150, "texto": "Has completado un encargo cooperativo de Ana."}]
    srv._m_coop(luis, {"que": "completar", "encargo": eid})
    assert luis.dinero == 1650 and len([m for n, m in enviados if n == "Luis" and m.get("ev") == "pago"]) == 1

    srv._m_coop(ana, {"que": "publicar", "descripcion": "Sin dinero", "recompensa": 999999})
    assert ana.dinero == 1850
    srv.coop_sale(ana)
    assert srv.salas_coop.salas[sid]["lider"] == "Luis"
    srv.coop_sale(luis)
    assert srv.salas_coop.salas[sid]["activa"] is False
    recargado = type(srv.salas_coop)()
    assert recargado.cargar(srv.alm.meta("salas_coop", {})) is True
    assert eid in recargado.encargos and recargado.encargos[eid]["completado"] is True


def test_cliente_coop_guarda_estado_y_cobra():
    from types import SimpleNamespace
    from juego.coop_cliente import CoopCliente

    class P:
        def __init__(self):
            self.sv = {}
            self.en_servidor = True
            self.red = SimpleNamespace(nombre="Ana", enviado=[], enviar=lambda m: self.red.enviado.append(m))
            self.j = SimpleNamespace(dinero=100, stats={})
            self.dichos, self.sonidos = [], []
            self.sis = SimpleNamespace()

        def decir(self, t, *a, **k):
            self.dichos.append(t)

        def son(self, n, **k):
            self.sonidos.append(n)

    p = P()
    cli = CoopCliente(p)
    p.sis.coop_cliente = cli
    cli.mensaje({"t": "coop", "ev": "estado", "salas": [{"id": "coop-0001", "activa": True}],
                 "encargos": [{"id": "enc-0001", "recompensa": 25}], "mi_sala": "coop-0001"})
    assert cli.sala()["id"] == "coop-0001" and len(cli.estado()["encargos"]) == 1
    cli.mensaje({"t": "coop", "ev": "pago", "n": 25})
    assert p.j.dinero == 125 and p.j.stats["dinero_ganado"] == 25 and p.sonidos == ["dinero"]
    cli.mensaje({"t": "coop", "ev": "reparto", "reparto": {"Ana": 51, "Luis": 50}, "total": 101})
    assert "Ana: 51" in p.dichos[-1] and "101" in p.dichos[-1]
    assert cli.enviar("listo", listo=True) is True
    assert p.red.enviado[-1] == {"t": "coop", "que": "listo", "listo": True}
    p.en_servidor = False
    assert cli.enviar("tablero") is False and cli.mi_nombre() == "Ana"


def test_menu_coop_crea_sala_y_publica_encargo():
    from types import SimpleNamespace
    from juego import menus_coop
    from juego.coop_cliente import CoopCliente

    class App:
        def __init__(self):
            self.abiertos, self.dichos = [], []

        def abrir(self, m):
            self.abiertos.append(m)

        def cerrar(self, m):
            self.abiertos.remove(m)

        def son(self, n):
            pass

        def decir(self, t, *a):
            self.dichos.append(t)

    p = SimpleNamespace(en_servidor=True, app=App(), sv={}, j=SimpleNamespace(dinero=500),
                        red=SimpleNamespace(nombre="Ana", enviado=[], enviar=lambda m: p.red.enviado.append(m)),
                        sis=SimpleNamespace(), decir=lambda *a, **k: None, son=lambda *a, **k: None)
    p.sis.coop_cliente = CoopCliente(p)
    menus_coop.abrir(p)
    assert p.red.enviado[-1] == {"t": "coop", "que": "tablero"}
    menu = p.app.abiertos[-1]
    textos = [o.texto for o in menu.opciones]
    assert any("Crear una sala cooperativa" in t for t in textos)
    assert any("Publicar un encargo" in t for t in textos)
    crear = next(o for o in menu.opciones if "Crear una sala cooperativa" in o.texto)
    crear.accion()
    actividades = p.app.abiertos[-1]
    next(o for o in actividades.opciones if o.texto == "Expedición").accion()
    plazas = p.app.abiertos[-1]
    next(o for o in plazas.opciones if o.texto == "Dos plazas").accion()
    assert {"t": "coop", "que": "crear", "actividad": "expedicion", "max": 2} in p.red.enviado
    p.sis.coop_cliente.mensaje({"t": "coop", "ev": "estado", "salas": [{"id": "coop-0001", "lider": "Ana", "actividad": "expedicion", "max": 2,
                                                                     "miembros": [{"nombre": "Ana", "listo": False}], "estado": {}}],
                               "encargos": [], "mi_sala": "coop-0001"})
    menu.actualizar(0.1)
    assert any("Sala coop-0001" in o.texto for o in menu.opciones)
    assert any("Estar listo" in o.texto for o in menu.opciones)
