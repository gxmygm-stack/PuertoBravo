"""Pruebas del motor de exploración subterránea por nodos (expedicion.py)."""
from types import SimpleNamespace
from juego import choques_mods, contenido, expedicion
from juego.estado_expedicion import EstadoExpedicion


def _partida_falsa():
    mensajes, ingresos, delitos = [], [], []
    j = SimpleNamespace(expedicion=EstadoExpedicion(), dinero=0, calor=0)
    p = SimpleNamespace(
        j=j,
        cfg={"expedicion": True},
        sis=SimpleNamespace(),
        decir=lambda msg, *a: mensajes.append(msg),
        pasar_horas=lambda h: None,
        dar_dinero=lambda n: setattr(j, "dinero", j.dinero + n),
        delito=lambda puntos, motivo, siempre=False: delitos.append((puntos, motivo, siempre)),
    )
    return p, mensajes, ingresos, delitos


def test_flujo_completo_de_salas_atajo_y_extraccion(monkeypatch):
    p, _, _, delitos = _partida_falsa()
    llamadas = []
    monkeypatch.setattr(contenido, "ingreso", lambda pl, fuente, n, **kw: llamadas.append((fuente, n)) or True)
    assert expedicion.entrar_sitio(p, "camara_norte") is True
    assert p.j.expedicion.sala_actual == "vestibulo"
    assert expedicion.mover_a_sala(p, "camara_central") is False
    assert expedicion.mover_a_sala(p, "pozo") is True
    assert expedicion.registrar_sala(p) == []
    assert "pozo" in p.j.expedicion.progreso_sitios["camara_norte"]["atajos"]
    assert expedicion.mover_a_sala(p, "camara_central") is True
    botin = expedicion.registrar_sala(p)
    assert len(botin) == 2
    assert expedicion.estado_sala(p, "camara_norte", "camara_central") == "saqueada"
    # Sin salida directa ni atajo en esta sala no se puede extraer.
    assert expedicion.extraer_y_liquidar(p) == 0
    assert p.j.expedicion.sitio_actual == "camara_norte"
    assert expedicion.mover_a_sala(p, "pozo") is True
    total = expedicion.extraer_y_liquidar(p)
    assert total == 370 and p.j.dinero == total
    assert llamadas == [("bajos_fondos", 370)]
    assert delitos and delitos[0][0] == 4
    assert expedicion.reiniciar_sitio(p, "camara_norte") is True
    assert expedicion.estado_sala(p, "camara_norte", "camara_central") == "nueva"


def test_permiso_legal_usa_oficios(monkeypatch):
    p, _, _, delitos = _partida_falsa()
    llamadas = []
    monkeypatch.setattr(contenido, "ingreso", lambda pl, fuente, n, **kw: llamadas.append((fuente, n)) or True)
    p.j.expedicion_intel = SimpleNamespace(permiso_arqueo=True)
    expedicion.entrar_sitio(p, "camara_norte")
    expedicion.registrar_sala(p)
    total = expedicion.extraer_y_liquidar(p)
    assert total == 35
    assert llamadas == [("oficios", 35)]
    assert delitos == []


def test_derrumbe_capacidad_y_choques():
    p, _, _, _ = _partida_falsa()
    expedicion.entrar_sitio(p, "camara_norte")
    expedicion.derrumbar_sala(p, "galeria")
    assert expedicion.mover_a_sala(p, "galeria") is False
    assert contenido.SISTEMAS.get("expedicion") == "delitos"
    assert {"sitios_expedicion", "botin_expedicion", "reliquias", "trampas", "tablas_botin", "equipos_expedicion"}.issubset(choques_mods.CONTENIDO)


def test_sitio_personalizado_por_mod():
    expedicion.configurar_sitios([{
        "id": "galeria_mod", "nombre": "Galería de prueba", "profundidad": 1, "entrada": "inicio",
        "salas": [{"id": "inicio", "nombre": "Inicio", "piso": 0, "conexiones": [], "salida": True, "botin": ["muestra_mod"]}],
    }])
    expedicion.configurar_botin([{"id": "muestra_mod", "nombre": "Muestra", "valor": 25}])
    p, _, _, _ = _partida_falsa()
    assert expedicion.entrar_sitio(p, "galeria_mod") is True
    assert expedicion.registrar_sala(p) == ["muestra_mod"]
    assert expedicion.extraer_y_liquidar(p) == 25
    assert expedicion.valor_botin("muestra_mod") == 25
    # Restaura los datos de serie para no contaminar otras pruebas.
    expedicion.configurar_sitios([])
    expedicion.configurar_botin([])


def test_subsistema_y_menu_ayuda():
    p, _, _, _ = _partida_falsa()
    sub = expedicion.Expedicion(p)

    assert sub.si() is True
    p.j.expedicion.progreso_sitios = {}
    # las opciones del lugar aceptan cementerio real aunque su tipo sea monumento
    l = SimpleNamespace(id="cementerio", tipo="monumento")
    ops = sub.opciones_lugar(l)
    assert len(ops) == 1 and ops[0].ayuda
    p.cfg["expedicion"] = False
    assert sub.si() is False and sub.opciones_lugar(l) == []


def test_menu_expedicion_lista_sitios_y_entra():
    p, _, _, _ = _partida_falsa()
    abiertos = []

    class App:
        def abrir(self, m):
            abiertos.append(m)

        def cerrar(self, m):
            pass

    p.app = App()
    m = expedicion.menu_expedicion(p, SimpleNamespace(id="cementerio", tipo="monumento"))
    assert m is not None and abiertos[-1] is m
    opciones = m.opciones
    assert any("Entrar en" in o.texto for o in opciones)
    assert all(o.ayuda for o in opciones)
    entrar = next(o for o in opciones if "Entrar en" in o.texto)
    entrar.accion()
    assert p.j.expedicion.sitio_actual == "camara_norte"
    assert p.j.expedicion.sala_actual == "vestibulo"
    m.refrescar(False)
    assert any("Registrar sala actual" in o.texto for o in m.opciones)

def test_extraccion_convierte_reliquias_y_no_las_liquida_como_chatarra(monkeypatch):
    p, mensajes, _, _ = _partida_falsa()
    llamadas = []
    vistos = []
    monkeypatch.setattr(contenido, "ingreso", lambda pl, fuente, n, **kw: llamadas.append((fuente, n)) or True)

    def al_extraer(pl, piezas, sitio_id=""):
        vistos.extend(piezas)
        return [x for x in piezas if x == "reliquia_x"]

    p.sis.expedicion_reliquias = SimpleNamespace(al_extraer=al_extraer, opciones_expedicion=lambda pl: [])
    expedicion.entrar_sitio(p, "camara_norte")
    p.j.expedicion.botin_pendiente = ["reliquia_x", "reliquia_x"]
    total = expedicion.extraer_y_liquidar(p)
    assert total == 0
    assert p.j.dinero == 0 and llamadas == []
    assert vistos == ["reliquia_x", "reliquia_x"]
    assert any("inventario de reliquias" in m for m in mensajes)


def test_menu_incluye_opciones_de_reliquias_y_guardias():
    from juego.menus import Opcion
    p, _, _, _ = _partida_falsa()
    abiertos = []

    class App:
        def abrir(self, m):
            abiertos.append(m)

        def cerrar(self, m):
            pass

    p.app = App()
    p.sis.expedicion_reliquias = SimpleNamespace(opciones_expedicion=lambda pl: [Opcion("Revisar reliquias", lambda: None, ayuda="Reliquias")])
    p.sis.expedicion_guardias = SimpleNamespace(opciones_expedicion=lambda pl: [Opcion("Enfrentarse al guardián", lambda: None, ayuda="Guardias")])
    m = expedicion.menu_expedicion(p)
    entrar = next(o for o in m.opciones if "Entrar en" in o.texto)
    entrar.accion()
    m.refrescar(False)
    textos = [o.texto for o in m.opciones]
    assert "Revisar reliquias" in textos and "Enfrentarse al guardián" in textos
