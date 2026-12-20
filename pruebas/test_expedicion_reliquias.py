"""Pruebas unitarias de expedicion_reliquias (tasación, restauración, colección, museo y canales de venta)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import contenido, expedicion_reliquias
from juego.estado_expedicion_reliquias import EstadoExpedicionReliquias


class _Cfg(dict):
    pass


def _partida_falsa(dinero=2000):
    mensajes, pagos, delitos = [], [], []
    j = SimpleNamespace(expedicion_reliquias=EstadoExpedicionReliquias(), dinero=dinero, ciudadania=40.0)
    cfg = _Cfg(expedicion_reliquias=True, sin_policia=False, sin_conexion=True)

    def pagar(n):
        pagos.append(n)
        if j.dinero < n:
            return False
        j.dinero -= n
        return True

    def dar_dinero(n):
        j.dinero += n

    def delito(puntos, texto=None, siempre=False, **kw):
        delitos.append((puntos, texto, siempre))

    p = SimpleNamespace(
        j=j,
        cfg=cfg,
        decir=lambda msg, *a: mensajes.append(msg),
        pagar=pagar,
        dar_dinero=dar_dinero,
        delito=delito,
        sis=SimpleNamespace(),
    )
    return p, mensajes, pagos, delitos


def test_catalogo_tasacion_y_replica():
    p, mensajes, pagos, _ = _partida_falsa()
    item = expedicion_reliquias.obtener_reliquia(p, "sello_falso")
    assert item and item["id"] == "sello_falso"
    assert expedicion_reliquias.estado_pieza(item) == "sin tasar"
    val = expedicion_reliquias.tasar_reliquia(p, "sello_falso")
    assert pagos == [30]
    assert item["tasada"] is True
    assert expedicion_reliquias.estado_pieza(item) == "réplica"
    assert 0 < val < expedicion_reliquias.valor_estimado(dict(item, autentica=True))
    # una réplica no se dona ni entra en subasta
    assert expedicion_reliquias.donar_al_museo(p, "sello_falso") is False
    assert expedicion_reliquias.vender_reliquia(p, "sello_falso", "subasta") == 0
    assert expedicion_reliquias.vender_reliquia(p, "sello_falso", "mercado_negro") > 0


def test_flujo_legal_restauracion_y_subasta():
    p, _, pagos, delitos = _partida_falsa()
    it = expedicion_reliquias.registrar_reliquia(
        p, "vasija_legal", categoria="ceramica", rareza="rara", integridad=40,
        contaminacion=5, autentica=True, legal=True, nombre="Vasija legal")
    crudo = expedicion_reliquias.valor_estimado(dict(it))
    val = expedicion_reliquias.tasar_reliquia(p, "vasija_legal")
    assert val == crudo
    # subasta exige tasada y cobra comisión del 15 %
    neto = expedicion_reliquias.vender_reliquia(p, "vasija_legal", "subasta")
    assert neto == int(round(val * 0.85))
    assert delitos == []
    assert p.j.dinero > 2000 - 30

    # restauración: limpia contaminación, sube integridad y tiene tope
    it2 = expedicion_reliquias.obtener_reliquia(p, "mascara_funeraria", legal=True)
    assert expedicion_reliquias.restaurar_reliquia(p, it2["id"]) is True
    assert it2["contaminacion"] == 0
    assert it2["integridad"] == 75
    assert expedicion_reliquias.restaurar_reliquia(p, it2["id"]) is True
    assert expedicion_reliquias.restaurar_reliquia(p, it2["id"]) is False
    assert pagos[-1] == 45 + 25


def test_mercado_negro_investigacion_y_delitos():
    p, mensajes, _, delitos = _partida_falsa()
    for i in range(3):
        it = expedicion_reliquias.registrar_reliquia(p, f"pieza_{i}", rareza="comun", integridad=80)
        gan = expedicion_reliquias.vender_reliquia(p, it["id"], "mercado_negro")
        assert gan > 0
    # tres ventas irregulares disparan la investigación (4.º delito extra)
    assert len(delitos) == 4
    assert delitos[-1][0] == 12
    assert any("investigación" in m for m in mensajes)


def test_donacion_museo_y_conjunto():
    p, _, _, _ = _partida_falsa()
    legal = expedicion_reliquias.registrar_reliquia(p, "legal1", autentica=True, legal=True)
    assert expedicion_reliquias.donar_al_museo(p, "legal1") is False  # sin tasar
    expedicion_reliquias.tasar_reliquia(p, legal["id"])
    assert expedicion_reliquias.donar_al_museo(p, "legal1") is True
    assert p.j.ciudadania == 45.0

    # completar el conjunto ajuar_norte en la colección privada da prestigio una sola vez
    base = p.j.ciudadania
    ids = ["fragmento_ceramica", "moneda_antigua", "vasija_tallada", "placa_bronce"]
    for rid in ids:
        it = expedicion_reliquias.obtener_reliquia(p, rid)
        assert expedicion_reliquias.guardar_en_coleccion(p, it["id"]) is True
    assert p.j.ciudadania == base + 6
    extra = expedicion_reliquias.obtener_reliquia(p, "fragmento_ceramica")
    expedicion_reliquias.guardar_en_coleccion(p, extra["id"])  # duplicado: no repite premio
    assert p.j.ciudadania == base + 6
    assert "ajuar_norte" in p.j.expedicion_reliquias.stats["conjuntos_completados"]


def test_al_extraer_convierte_reliquias_y_compra():
    p, _, _, _ = _partida_falsa()
    convertidas = expedicion_reliquias.al_extraer(p, ["moneda_antigua", "chatarra", {"id": "x", "reliquia": "lampara_aceite"}])
    assert convertidas == ["moneda_antigua", {"id": "x", "reliquia": "lampara_aceite"}]
    assert {r["id"] for r in p.j.expedicion_reliquias.reliquias} == {"moneda_antigua", "lampara_aceite"}
    it = expedicion_reliquias.comprar_reliquia(p, "vasija_tallada")
    assert it and any(r["origen"] == "compra" for r in p.j.expedicion_reliquias.reliquias)


def test_canal_y_reliquia_personalizados_por_mod():
    expedicion_reliquias.configurar({
        "reliquias": [{"id": "rel_mod", "nombre": "Reliquia mod", "categoria": "mod", "rareza": "rara",
                       "integridad": 100, "autentica": True, "legal": True, "valor_base": 300}],
        "canales_reliquia": [{"id": "casa_mod", "nombre": "Casa mod", "factor_pct": 80, "comision_pct": 10,
                              "exige_legal": True, "requiere_tasada": True, "requiere_autentica": True,
                              "fuente": "oficios", "delito": 0, "investigacion": 0, "prestigio": 0,
                              "ayuda": "Canal de prueba."}],
    })
    try:
        p, _, _, _ = _partida_falsa()
        it = expedicion_reliquias.obtener_reliquia(p, "rel_mod")
        assert it["nombre"] == "Reliquia mod"
        expedicion_reliquias.tasar_reliquia(p, it["id"])
        assert expedicion_reliquias.vender_reliquia(p, it["id"], "casa_mod") > 0
        # canal desconocido sigue funcionando como salida genérica heredada
        expedicion_reliquias.registrar_reliquia(p, "libre", rareza="unica", legal=True)
        assert expedicion_reliquias.vender_reliquia(p, "libre", "coleccionista_mod") > 0
    finally:
        expedicion_reliquias.configurar({"reliquias": [], "canales_reliquia": []})


def test_menus_con_ayuda_y_canales_bloqueados():
    p, _, _, _ = _partida_falsa()
    abiertos = []

    class App:
        def abrir(self, m):
            abiertos.append(m)

        def cerrar(self, m):
            pass

    p.app = App()
    it = expedicion_reliquias.registrar_reliquia(p, "menu1", rareza="comun", legal=False)
    m = expedicion_reliquias.menu_reliquias(p)
    assert m is not None and all(o.ayuda for o in m.opciones)
    det = expedicion_reliquias.menu_reliquia(p, it["id"])
    assert det is not None and all(o.ayuda for o in det.opciones)
    textos = [o.texto for o in det.opciones]
    assert any("No se puede vender en Casa de subastas" in t for t in textos)
    assert any("Mercado negro" in t for t in textos)
    sub = expedicion_reliquias.ExpedicionReliquias(p)
    assert sub.opciones_lugar(SimpleNamespace(id="museo", tipo="monumento"))
    assert sub.opciones_expedicion(p) and sub.opciones_expedicion(p)[0].ayuda
    assert contenido.SISTEMAS.get("expedicion_reliquias") == "delitos"