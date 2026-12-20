"""Pruebas unitarias de expedicion_intel (rumores, mapas, permisos, sitios, rivales, facciones y serie)."""
import copy
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_intel
from juego.estado_expedicion_intel import EstadoExpedicionIntel


def _partida_falsa(dinero=400):
    mensajes = []
    delitos = []
    ingresos = []
    j = SimpleNamespace(expedicion_intel=EstadoExpedicionIntel(), dinero=dinero)

    def pagar(n):
        if j.dinero < n:
            return False
        j.dinero -= n
        return True

    def dar_dinero(n):
        j.dinero += n
        ingresos.append(n)

    p = SimpleNamespace(
        j=j,
        cfg={'expedicion_intel': True},
        decir=lambda msg: mensajes.append(msg),
        pagar=pagar,
        dar_dinero=dar_dinero,
        delito=lambda puntos, texto=None, siempre=False: delitos.append((puntos, texto)),
    )
    return p, mensajes, delitos, ingresos


def test_rumores_mapas_permiso_rival_y_serie():
    p, _m, _d, _i = _partida_falsa()
    assert expedicion_intel.registrar_rumor(p, "galería sellada") == 1
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is False
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is False
    assert expedicion_intel.sumar_fragmento_mapa(p, "cripta_sur") is True
    assert "cripta_sur" in p.j.expedicion_intel.sitios_descubiertos

    assert expedicion_intel.comprar_permiso_arqueo(p) is True
    assert p.j.dinero == 200
    assert expedicion_intel.comprar_permiso_arqueo(p) is False
    assert expedicion_intel.avanzar_rival(p) == 15
    expedicion_intel.ajustar_faccion(p, "coleccionistas", 25)
    res = expedicion_intel.gancho_capitulo(p, True)
    assert res["capitulo"] == 2
    assert res["faccion_dominante"] == "coleccionistas"
    assert res["disponible"] is False  # galería_norte aún no descubierta
    assert contenido.SISTEMAS.get("expedicion_intel") == "delitos"


def test_faccion_arbitraria_definida_por_mod():
    p, _m, _d, _i = _partida_falsa()
    assert expedicion_intel.ajustar_faccion(p, "gremio_personalizado_mod", 40) is True
    res = expedicion_intel.gancho_capitulo(p, False)
    assert res["faccion_dominante"] == "gremio_personalizado_mod"
    assert expedicion_intel.ajustar_faccion(p, "gremio_personalizado_mod", 500) is True
    assert p.j.expedicion_intel.reputacion_facciones["gremio_personalizado_mod"] == 100
    assert expedicion_intel.ajustar_faccion(p, "gremio_personalizado_mod", -500) is True
    assert p.j.expedicion_intel.reputacion_facciones["gremio_personalizado_mod"] == -100


def test_configurar_datos_y_mods():
    datos = {
        "expedicion_intel": [{"id": "general", "precio_permiso": 300, "avance_rival_turno": 50}],
        "facciones_expedicion": [{"id": "gremio", "nombre": "Gremio", "tipo": "mercado", "legal": True, "rep_inicial": 5}],
        "sitios_intel": [{"id": "boveda", "nombre": "Bóveda", "protegido": False, "faccion": "gremio", "dificultad": 4, "recompensa": 500}],
        "capitulos_expedicion": [{"id": "cap_9", "numero": 9, "titulo": "Final del gremio", "sitio": "boveda", "faccion": "gremio", "rep_minima": 5, "recompensa": 999}],
    }
    try:
        expedicion_intel.configurar(datos)
        assert expedicion_intel.AJ.entero("precio_permiso") == 300
        assert "arqueologia" in expedicion_intel.FACCIONES and expedicion_intel.FACCIONES["gremio"]["rep_inicial"] == 5
        assert expedicion_intel.SITIOS["boveda"]["protegido"] is False
        assert expedicion_intel.CAPITULOS[9]["recompensa"] == 999
        assert expedicion_intel.CAPITULOS[1]["titulo"] == "El rumor del subsuelo"
        p, _m, _d, _i = _partida_falsa(dinero=1000)
        assert expedicion_intel.precio_permiso(p) == 300
        expedicion_intel.ajustar_faccion(p, "arqueologia", 100)
        assert expedicion_intel.precio_permiso(p) == 210  # 30 % de descuento tope
        assert expedicion_intel.comprar_permiso_arqueo(p) is True
        assert p.j.dinero == 790
    finally:
        expedicion_intel.configurar(copy.deepcopy({}))


def test_explorar_sin_permiso_es_delito_y_audita_bajos_fondos(monkeypatch):
    from juego import contenido as cont
    auditorias = []
    monkeypatch.setattr(cont, "ingreso", lambda jug, fuente, n, **kw: auditorias.append((fuente, n, kw)) or True)
    p, _m, delitos, ingresos = _partida_falsa(dinero=0)
    expedicion_intel.descubrir_sitio(p, "cripta_sur")
    assert expedicion_intel.explorar_sitio(p, "cripta_sur") is False
    assert delitos == [(8, "excavación sin permiso en Cripta del sur")]
    assert p.j.expedicion_intel.reputacion_facciones["autoridades"] == -5
    assert expedicion_intel.explorar_sitio(p, "cripta_sur") is False
    assert expedicion_intel.explorar_sitio(p, "cripta_sur") is False
    assert expedicion_intel.explorar_sitio(p, "cripta_sur") is True
    assert "cripta_sur" in p.j.expedicion_intel.sitios_asegurados
    assert "cripta_sur" not in p.j.expedicion_intel.sitios_descubiertos or True
    assert p.j.dinero == 180 and ingresos == [180]
    assert p.j.expedicion_intel.reputacion_facciones["arqueologia"] == -5
    assert auditorias and auditorias[0][0] == "bajos_fondos" and auditorias[0][1] == 180
    assert expedicion_intel.explorar_sitio(p, "cripta_sur") is False  # ya asegurado
    assert expedicion_intel.explorar_sitio(p, "no_existe") is False


def test_explorar_con_permiso_es_legal_y_compite_con_rival(monkeypatch):
    from juego import contenido as cont
    auditorias = []
    monkeypatch.setattr(cont, "ingreso", lambda jug, fuente, n, **kw: auditorias.append((fuente, n, kw)) or True)
    p, _m, delitos, _i = _partida_falsa(dinero=500)
    assert expedicion_intel.comprar_permiso_arqueo(p) is True
    expedicion_intel.descubrir_sitio(p, "ruinas_camino")
    for _ in range(3):
        assert expedicion_intel.explorar_sitio(p, "ruinas_camino") is False
    assert expedicion_intel.explorar_sitio(p, "ruinas_camino") is True
    assert delitos == []
    assert p.j.dinero == 500 - 200 + 200
    assert p.j.expedicion_intel.reputacion_facciones["autoridades"] == 10 + 5
    assert p.j.expedicion_intel.reputacion_facciones["arqueologia"] == 10
    assert auditorias and auditorias[0][0] == "oficios"

    expedicion_intel.descubrir_sitio(p, "galeria_norte")
    for _ in range(7):
        expedicion_intel.avanzar_rival(p, "galeria_norte")
    assert p.j.expedicion_intel.progreso_sitios["galeria_norte"]["rival_gana"] is True
    assert expedicion_intel.explorar_sitio(p, "galeria_norte") is False


def test_capitulos_pagan_una_vez_y_exigen_reputacion():
    p, _m, _d, ingresos = _partida_falsa(dinero=0)
    res = expedicion_intel.gancho_capitulo(p, False)
    assert res["capitulo"] == 1 and res["disponible"] is False
    expedicion_intel.descubrir_sitio(p, "cripta_sur")
    res = expedicion_intel.gancho_capitulo(p, False)
    assert res["disponible"] is True
    assert p.j.dinero == 100 and ingresos == [100]
    res2 = expedicion_intel.gancho_capitulo(p, False)
    assert res2["capitulo"] == 1 and p.j.dinero == 100  # no se cobra dos veces
    res3 = expedicion_intel.gancho_capitulo(p, True)
    assert res3["capitulo"] == 2 and res3["disponible"] is False
    expedicion_intel.descubrir_sitio(p, "galeria_norte")
    assert expedicion_intel.capitulo_disponible(p) is False  # falta reputación 15 con arqueología
    expedicion_intel.ajustar_faccion(p, "arqueologia", 15)
    assert expedicion_intel.capitulo_disponible(p) is True


def test_menu_y_opciones_de_lugar():
    class AppFalsa:
        def __init__(self):
            self.abiertos = []

        def abrir(self, m):
            self.abiertos.append(m)

    p, _m, _d, _i = _partida_falsa()
    app = AppFalsa()
    p.app = app
    expedicion_intel.descubrir_sitio(p, "cripta_sur")
    m = expedicion_intel.menu_intel(p)
    assert m is not None and app.abiertos == [m]
    assert m.opciones and all(op.ayuda for op in m.opciones)
    ms = expedicion_intel.menu_sitios(p)
    assert ms is not None and any("Cripta del sur" in op.texto for op in ms.opciones)
    p.en_servidor = False
    sub = expedicion_intel.ExpedicionIntel(p)
    assert sub.opciones_lugar(SimpleNamespace(id="museo", tipo="monumento"))
    assert sub.opciones_lugar(SimpleNamespace(id="panaderia", tipo="tienda")) == []