"""Ciclo de vida completo de reliquias: tasación, restauración, colección, museo, subasta y mercado negro.

- Catálogo declarativo de reliquias y canales de venta en evolucion.json (secciones «reliquias» y
  «canales_reliquia»), ampliable por mods.
- Cada reliquia guarda nombre, categoría, época, rareza, integridad, fragilidad, autenticidad,
  contaminación, conjunto, procedencia y legalidad. La autenticidad solo se revela al tasar.
- Flujo completo: obtención desde el botín de expedición, tasación pagada, restauración,
  colección privada con bonus de conjunto, donación al museo con prestigio legal, y venta en
  subasta, coleccionista privado o mercado negro con comisiones, auditoría de ingresos y
  seguimiento policial (investigación) si el canal es irregular.
"""
from . import contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_reliquias", {
    "precio_tasacion": 30,
    "precio_restaurar": 45,
    "coste_restaurar_extra": 25,
    "valor_base_comun": 90,
    "valor_base_rara": 210,
    "valor_base_unica": 420,
    "bonus_autentica_pct": 40,
    "penalizacion_replica_pct": 35,
    "penalizacion_contaminacion_pct": 6,
    "contaminacion_tope_pct": 30,
    "bonus_conjunto_pct": 20,
    "integridad_restauracion": 30,
    "max_restauraciones": 2,
    "prestigio_donacion": 5,
    "prestigio_donacion_ilegal": 2,
    "prestigio_conjunto": 6,
    "calor_venta_ilegal": 6,
    "calor_investigacion": 12,
    "umbral_investigacion": 3,
}, {
    "frases_anadir": ["Añades la reliquia «{nombre}» ({cat}, integridad {intg}%) al inventario de hallazgos."],
    "frases_tasar": ["Tasación completada para «{nombre}»: {estado}, valor estimado {euros}."],
    "frases_ya_tasada": ["«{nombre}» ya está tasada: {estado}, valor estimado {euros}."],
    "frases_sin_dinero": ["No tienes {euros} para pagar el coste."],
    "frases_restaurar": ["Restauras «{nombre}»: integridad subida al {intg}% y contaminación eliminada."],
    "frases_restaurar_tope": ["«{nombre}» ya no admite más restauraciones sin dañarla."],
    "frases_donar": ["Donas «{nombre}» al museo local y ganas {pts} puntos de prestigio."],
    "frases_donar_sin_tasar": ["El museo exige una tasación previa antes de aceptar «{nombre}»."],
    "frases_donar_replica": ["El museo rechaza «{nombre}»: la tasación la declara una réplica."],
    "frases_coleccion": ["Guardas «{nombre}» en tu colección privada."],
    "frases_conjunto": ["Completas el conjunto «{conjunto}» y ganas {pts} puntos de prestigio."],
    "frases_vender": ["Colocas «{nombre}» en {canal} por {euros} netos."],
    "frases_canal_no_legal": ["{canal} no acepta piezas sin procedencia legal."],
    "frases_canal_sin_tasar": ["{canal} exige tasar la pieza antes de ofrecerla."],
    "frases_canal_replica": ["{canal} rechaza la pieza: la tasación la declara una réplica."],
    "frases_investigacion": ["La policía sigue el rastro de tus ventas irregulares y abre una investigación."],
    "frases_no_existe": ["No se encontró la reliquia indicada."],
    "frases_comprada": ["Adquieres «{nombre}» por {euros}."],
    "etiqueta_autentica": ["auténtica"],
    "etiqueta_replica": ["réplica"],
    "etiqueta_sin_tasar": ["sin tasar"],
    "tipos_lugar": ["museo", "cementerio", "ruinas", "cripta", "monumento", "empenos", "descampado"],
})

CANALES_SERIE = {
    "subasta": {"id": "subasta", "nombre": "Casa de subastas", "factor_pct": 100, "comision_pct": 15,
                "exige_legal": True, "requiere_tasada": True, "requiere_autentica": True,
                "fuente": "oficios", "delito": 0, "investigacion": 0, "prestigio": 1,
                "ayuda": "Paga el mejor precio, pero exige pieza auténtica, tasada y con procedencia legal; cobra comisión."},
    "coleccionista": {"id": "coleccionista", "nombre": "Coleccionista privado", "factor_pct": 90, "comision_pct": 0,
                      "exige_legal": False, "requiere_tasada": True, "requiere_autentica": True,
                      "fuente": "auto", "delito": 3, "investigacion": 1, "prestigio": 0,
                      "ayuda": "Compra piezas auténticas y tasadas sin preguntar por papeles; si es ilegal, deja rastro."},
    "mercado_negro": {"id": "mercado_negro", "nombre": "Mercado negro", "factor_pct": 55, "comision_pct": 0,
                      "exige_legal": False, "requiere_tasada": False, "requiere_autentica": False,
                      "fuente": "bajos_fondos", "delito": 6, "investigacion": 1, "prestigio": 0,
                      "ayuda": "Paga poco y no pregunta nada, pero suma búsqueda policial y puede abrir una investigación."},
}
RELIQUIAS_SERIE = {
    "fragmento_ceramica": {"id": "fragmento_ceramica", "nombre": "Fragmento de cerámica", "categoria": "ceramica",
                           "epoca": "antigua", "rareza": "comun", "integridad": 55, "fragilidad": 35,
                           "autentica": True, "contaminacion": 1, "conjunto": "ajuar_norte",
                           "valor_base": 35, "legal": False,
                           "descripcion": "Borde decorado de un cuenco ritual."},
    "moneda_antigua": {"id": "moneda_antigua", "nombre": "Moneda antigua", "categoria": "numismatica",
                       "epoca": "antigua", "rareza": "comun", "integridad": 70, "fragilidad": 20,
                       "autentica": True, "contaminacion": 0, "conjunto": "ajuar_norte",
                       "valor_base": 90, "legal": False,
                       "descripcion": "Acuñación gastada con una efigie borrosa."},
    "vasija_tallada": {"id": "vasija_tallada", "nombre": "Vasija tallada", "categoria": "ceramica",
                       "epoca": "antigua", "rareza": "rara", "integridad": 65, "fragilidad": 45,
                       "autentica": True, "contaminacion": 1, "conjunto": "ajuar_norte",
                       "valor_base": 160, "legal": False,
                       "descripcion": "Vasija con relieves de figuras y serpientes."},
    "placa_bronce": {"id": "placa_bronce", "nombre": "Placa de bronce", "categoria": "metal",
                     "epoca": "antigua", "rareza": "rara", "integridad": 75, "fragilidad": 25,
                     "autentica": True, "contaminacion": 2, "conjunto": "ajuar_norte",
                     "valor_base": 210, "legal": False,
                     "descripcion": "Placa con inscripciones rituales en relieve."},
    "lampara_aceite": {"id": "lampara_aceite", "nombre": "Lámpara de aceite", "categoria": "utensilio",
                       "epoca": "antigua", "rareza": "comun", "integridad": 60, "fragilidad": 30,
                       "autentica": True, "contaminacion": 1, "conjunto": "", "valor_base": 70, "legal": False,
                       "descripcion": "Lámpara de barro con restos de hollín."},
    "mascara_funeraria": {"id": "mascara_funeraria", "nombre": "Máscara funeraria", "categoria": "orfebreria",
                          "epoca": "clasica", "rareza": "unica", "integridad": 45, "fragilidad": 70,
                          "autentica": True, "contaminacion": 3, "conjunto": "", "valor_base": 420, "legal": False,
                          "descripcion": "Máscara ceremonial con incrustaciones de jade."},
    "sello_falso": {"id": "sello_falso", "nombre": "Sello lacrado", "categoria": "documento", "epoca": "colonial",
                    "rareza": "rara", "integridad": 80, "fragilidad": 25, "autentica": False, "contaminacion": 0,
                    "conjunto": "", "valor_base": 190, "legal": False,
                    "descripcion": "Sello con cuño de lacre; parece antiguo, pero hay que verificarlo."},
}
_RELIQUIAS_MOD = {}
_CANALES_MOD = {}


def _est(p):
    return p.j.expedicion_reliquias


def configurar(d):
    """Carga catálogos declarativos de datos y mods (llamado en mundo.configurar_modulos)."""
    _RELIQUIAS_MOD.clear()
    _CANALES_MOD.clear()
    for r in (d.get("reliquias") or []):
        if isinstance(r, dict) and r.get("id"):
            _RELIQUIAS_MOD[str(r["id"])] = r
    for c in (d.get("canales_reliquia") or []):
        if isinstance(c, dict) and c.get("id"):
            _CANALES_MOD[str(c["id"])] = c


def reliquias_disponibles():
    merged = {k: dict(v) for k, v in RELIQUIAS_SERIE.items()}
    merged.update(_RELIQUIAS_MOD)
    return merged


def canales_disponibles():
    merged = {k: dict(v) for k, v in CANALES_SERIE.items()}
    merged.update(_CANALES_MOD)
    return merged


def _canal_def(canal):
    d = canales_disponibles().get(str(canal))
    if d:
        return d
    # Canal definido por un mod o llamada heredada: se acepta como canal discreto genérico.
    return {"id": str(canal), "nombre": str(canal), "factor_pct": 70, "comision_pct": 0,
            "exige_legal": False, "requiere_tasada": False, "requiere_autentica": False,
            "fuente": "auto", "delito": 0, "investigacion": 0, "prestigio": 0, "ayuda": ""}


def _buscar(est, rid):
    for r in est.reliquias:
        if r.get("id") == rid:
            return r
    return None


def _buscar_en(lista, rid):
    for r in lista:
        if r.get("id") == rid:
            return r
    return None


def _pagar(p, coste):
    coste = max(0, int(coste or 0))
    if coste <= 0:
        return True
    fn = getattr(p, "pagar", None)
    if callable(fn):
        return bool(fn(coste))
    dinero = int(getattr(getattr(p, "j", None), "dinero", 0) or 0)
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    return True


def _dar_dinero(p, n):
    fn = getattr(p, "dar_dinero", None)
    if callable(fn):
        fn(n)
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0) or 0) + int(n)


def _prestigio(p, pts):
    pts = int(pts or 0)
    if not pts:
        return
    try:
        from . import prestigio_vivo
        prestigio_vivo.cambiar(p, pts)
        return
    except Exception:
        pass
    j = getattr(p, "j", None)
    if j is None:
        return
    if hasattr(j, "ciudadania"):
        try:
            j.ciudadania = max(0.0, min(100.0, float(j.ciudadania) + pts))
            return
        except (TypeError, ValueError):
            pass
    if isinstance(getattr(j, "prestigio", None), (int, float)):
        j.prestigio = int(j.prestigio) + pts


def _rareza_base(rareza):
    if rareza == "rara":
        return AJ("valor_base_rara")
    if rareza in ("unica", "única", "legendaria"):
        return AJ("valor_base_unica")
    return AJ("valor_base_comun")


def conjunto_completo(est, conjunto):
    """True si todas las piezas del catálogo que comparten conjunto están en la colección privada."""
    conjunto = str(conjunto or "").strip()
    if not conjunto:
        return False
    miembros = [rid for rid, r in reliquias_disponibles().items() if str(r.get("conjunto") or "") == conjunto]
    if len(miembros) < 2:
        return False
    en_coleccion = {str(x.get("id")) for x in est.coleccion if isinstance(x, dict)}
    return all(rid in en_coleccion for rid in miembros)


def valor_estimado(item, est=None):
    """Calcula el valor económico según rareza, integridad, contaminación, autenticidad y conjunto."""
    raw = item.get("valor_base")
    try:
        base = float(raw) if raw not in (None, "") else float(_rareza_base(str(item.get("rareza") or "comun")))
    except (TypeError, ValueError):
        base = float(_rareza_base("comun"))
    factor_int = max(0.25, float(item.get("integridad", 50) or 0) / 100.0)
    contam = max(0, int(item.get("contaminacion", 0) or 0))
    tope = float(AJ("contaminacion_tope_pct")) / 100.0
    factor_cont = 1.0 - min(tope, contam * float(AJ("penalizacion_contaminacion_pct")) / 100.0)
    val = base * factor_int * max(0.1, factor_cont)
    if item.get("autentica"):
        val *= 1.0 + float(AJ("bonus_autentica_pct")) / 100.0
    else:
        val *= float(AJ("penalizacion_replica_pct")) / 100.0
    if est is not None and conjunto_completo(est, item.get("conjunto")):
        val *= 1.0 + float(AJ("bonus_conjunto_pct")) / 100.0
    return int(round(max(0.0, val)))


def estado_pieza(item):
    """Etiqueta legible de autenticidad; oculta la verdad hasta que se tasa."""
    if not item.get("tasada"):
        return tr(AJ.frase("etiqueta_sin_tasar"))
    return tr(AJ.frase("etiqueta_autentica")) if item.get("autentica") else tr(AJ.frase("etiqueta_replica"))


def registrar_reliquia(p, rid, categoria="ceramica", epoca="antigua", rareza="comun",
                       integridad=60, fragilidad=40, autentica=True, contaminacion=0,
                       conjunto="", origen="sitio", legal=False, nombre=None, valor_base=None,
                       descripcion=""):
    """Registra una nueva reliquia con todos sus metadatos de ciclo de vida."""
    est = _est(p)
    lista = list(est.reliquias)
    base_id = str(rid)
    uid, n = base_id, 1
    existentes = {str(x.get("id")) for x in lista} | {str(x.get("id")) for x in est.coleccion}
    while uid in existentes:
        n += 1
        uid = f"{base_id}#{n}"
    item = {
        "id": uid,
        "nombre": str(nombre or base_id),
        "categoria": str(categoria),
        "epoca": str(epoca),
        "rareza": str(rareza or "comun"),
        "integridad": max(0, min(100, int(integridad))),
        "fragilidad": max(0, min(100, int(fragilidad))),
        "autentica": bool(autentica),
        "tasada": False,
        "contaminacion": max(0, int(contaminacion)),
        "conjunto": str(conjunto),
        "origen": str(origen),
        "legal": bool(legal),
        "restauraciones": 0,
        "valor_base": valor_base,
        "descripcion": str(descripcion or ""),
    }
    lista.append(item)
    est.reliquias = lista
    est.stats = dict(est.stats)
    est.stats["obtenidas"] = int(est.stats.get("obtenidas", 0)) + 1
    p.decir(tr(AJ.frase("frases_anadir", id=uid, nombre=tr(item["nombre"]), cat=tr(item["categoria"]),
                       intg=item["integridad"])))
    return item


def obtener_reliquia(p, rid_catalogo, origen="sitio", legal=None):
    """Crea una reliquia del catálogo (datos o mods) y la añade al inventario de hallazgos."""
    d = reliquias_disponibles().get(str(rid_catalogo))
    if not d:
        return None
    if legal is None:
        legal = bool(d.get("legal", False))
    return registrar_reliquia(
        p, d["id"], categoria=d.get("categoria", "ceramica"), epoca=d.get("epoca", "antigua"),
        rareza=d.get("rareza", "comun"), integridad=d.get("integridad", 60),
        fragilidad=d.get("fragilidad", 40), autentica=d.get("autentica", True),
        contaminacion=d.get("contaminacion", 0), conjunto=d.get("conjunto", ""),
        origen=origen, legal=legal, nombre=d.get("nombre", d["id"]),
        valor_base=d.get("valor_base"), descripcion=d.get("descripcion", ""))


def al_extraer(p, piezas, sitio_id=""):
    """Gancho del motor de expedición: convierte las piezas de botín que sean reliquias del catálogo.

    Devuelve la lista de identificadores de botín que pasaron al inventario de reliquias (para que
    el motor no las liquide como chatarra). Funciona aunque el módulo de expedición no esté activo.
    """
    convertidas = []
    if not piezas:
        return convertidas
    try:
        permiso = bool(getattr(getattr(p.j, "expedicion_intel", None), "permiso_arqueo", False))
    except Exception:
        permiso = False
    botines = {}
    try:
        from . import expedicion as _exp
        if hasattr(_exp, "botines_disponibles"):
            botines = _exp.botines_disponibles()
    except Exception:
        botines = {}
    for pieza in list(piezas):
        pid = str(pieza.get("id") if isinstance(pieza, dict) else pieza)
        rel_id = None
        if isinstance(pieza, dict) and pieza.get("reliquia"):
            rel_id = str(pieza["reliquia"])
        elif pid in reliquias_disponibles():
            rel_id = pid
        else:
            b = botines.get(pid)
            if isinstance(b, dict) and b.get("reliquia"):
                rel_id = str(b["reliquia"])
        if not rel_id or rel_id not in reliquias_disponibles():
            continue
        item = obtener_reliquia(p, rel_id, origen=str(sitio_id or "sitio"), legal=True if permiso else None)
        if item is not None:
            convertidas.append(pieza if isinstance(pieza, dict) else pid)
    return convertidas


def tasar_reliquia(p, rid):
    """Tasa una reliquia: cobra la tasa, revela autenticidad y valor real."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        p.decir(tr(AJ.frase("frases_no_existe")))
        return 0
    if item.get("tasada"):
        val = valor_estimado(item, est)
        p.decir(tr(AJ.frase("frases_ya_tasada", id=rid, nombre=tr(item["nombre"]),
                           estado=estado_pieza(item), euros=euros(val))))
        return val
    coste = AJ.entero("precio_tasacion")
    if not _pagar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=euros(coste))))
        return 0
    item["tasada"] = True
    est.stats = dict(est.stats)
    est.stats["tasaciones"] = int(est.stats.get("tasaciones", 0)) + 1
    val = valor_estimado(item, est)
    p.decir(tr(AJ.frase("frases_tasar", id=rid, nombre=tr(item["nombre"]),
                       estado=estado_pieza(item), euros=euros(val))))
    return val


def restaurar_reliquia(p, rid):
    """Mejora la integridad y limpia la contaminación; cobra según rareza y admite un máximo de veces."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    if int(item.get("restauraciones", 0)) >= AJ.entero("max_restauraciones"):
        p.decir(tr(AJ.frase("frases_restaurar_tope", id=rid, nombre=tr(item["nombre"]))))
        return False
    coste = AJ.entero("precio_restaurar")
    if str(item.get("rareza") or "comun") != "comun":
        coste += AJ.entero("coste_restaurar_extra")
    if not _pagar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=euros(coste))))
        return False
    item["integridad"] = min(100, int(item.get("integridad", 0)) + AJ.entero("integridad_restauracion"))
    item["contaminacion"] = 0
    item["restauraciones"] = int(item.get("restauraciones", 0)) + 1
    est.stats = dict(est.stats)
    est.stats["restauraciones"] = int(est.stats.get("restauraciones", 0)) + 1
    p.decir(tr(AJ.frase("frases_restaurar", id=rid, nombre=tr(item["nombre"]), intg=item["integridad"])))
    return True


def guardar_en_coleccion(p, rid):
    """Pasa la reliquia a la colección privada y premia completar un conjunto."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.coleccion = list(est.coleccion) + [item]
    p.decir(tr(AJ.frase("frases_coleccion", id=rid, nombre=tr(item["nombre"]))))
    conjunto = str(item.get("conjunto") or "")
    if conjunto and conjunto_completo(est, conjunto):
        completos = list((est.stats or {}).get("conjuntos_completados", []))
        if conjunto not in completos:
            completos.append(conjunto)
            est.stats = dict(est.stats)
            est.stats["conjuntos_completados"] = completos
            pts = AJ.entero("prestigio_conjunto")
            _prestigio(p, pts)
            p.decir(tr(AJ.frase("frases_conjunto", conjunto=tr(conjunto), pts=pts)))
    return True


def donar_al_museo(p, rid):
    """Dona la reliquia auténtica y tasada al museo: prestigio legal, más si la pieza es legal."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    if not item.get("tasada"):
        p.decir(tr(AJ.frase("frases_donar_sin_tasar", id=rid, nombre=tr(item["nombre"]))))
        return False
    if not item.get("autentica"):
        p.decir(tr(AJ.frase("frases_donar_replica", id=rid, nombre=tr(item["nombre"]))))
        return False
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.donadas = int(est.donadas) + 1
    est.stats = dict(est.stats)
    est.stats["donadas"] = int(est.stats.get("donadas", 0)) + 1
    pts = AJ.entero("prestigio_donacion") if item.get("legal") else AJ.entero("prestigio_donacion_ilegal")
    _prestigio(p, pts)
    p.decir(tr(AJ.frase("frases_donar", id=rid, nombre=tr(item["nombre"]), pts=pts)))
    return True


def canal_permitido(item, canal):
    """Devuelve (permitido, motivo) para ofrecer o vender una pieza en un canal concreto."""
    c = _canal_def(canal)
    if c.get("exige_legal") and not item.get("legal"):
        return False, tr(AJ.frase("frases_canal_no_legal", canal=tr(c.get("nombre", canal))))
    if c.get("requiere_tasada") and not item.get("tasada"):
        return False, tr(AJ.frase("frases_canal_sin_tasar", canal=tr(c.get("nombre", canal))))
    if c.get("requiere_autentica") and not item.get("autentica"):
        return False, tr(AJ.frase("frases_canal_replica", canal=tr(c.get("nombre", canal))))
    return True, tr(str(c.get("ayuda") or ""))


def vender_reliquia(p, rid, canal="mercado_negro"):
    """Vende en el canal indicado aplicando requisitos, comisión, auditoría de ingresos e investigación."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        p.decir(tr(AJ.frase("frases_no_existe")))
        return 0
    c = _canal_def(canal)
    ok, motivo = canal_permitido(item, canal)
    if not ok:
        p.decir(motivo)
        return 0
    bruto = valor_estimado(item, est) * float(c.get("factor_pct", 100)) / 100.0
    comision = bruto * float(c.get("comision_pct", 0)) / 100.0
    neto = max(0, int(round(bruto - comision)))
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.vendidas = int(est.vendidas) + 1
    fuente = str(c.get("fuente") or "auto")
    if fuente == "auto":
        fuente = "oficios" if item.get("legal") else "bajos_fondos"
    if neto > 0:
        contenido.ingreso(p, fuente, neto)
        _dar_dinero(p, neto)
    est.stats = dict(est.stats)
    est.stats["vendidas"] = int(est.stats.get("vendidas", 0)) + 1
    est.stats["ingresos"] = int(est.stats.get("ingresos", 0)) + neto
    p.decir(tr(AJ.frase("frases_vender", id=rid, nombre=tr(item["nombre"]),
                       canal=tr(str(c.get("nombre", canal))), euros=euros(neto))))
    delito = int(c.get("delito", 0) or 0)
    if delito > 0:
        fn = getattr(p, "delito", None)
        if callable(fn):
            fn(delito, tr("tráfico de reliquias"), siempre=True)
        inv = int(c.get("investigacion", 0) or 0)
        if inv > 0:
            est.investigacion = int(est.investigacion) + inv
            if est.investigacion >= AJ.entero("umbral_investigacion"):
                est.investigacion = 0
                est.stats["investigaciones"] = int(est.stats.get("investigaciones", 0)) + 1
                if callable(fn):
                    fn(AJ.entero("calor_investigacion"), tr("red de expolio investigada"), siempre=True)
                p.decir(tr(AJ.frase("frases_investigacion")))
    pts = int(c.get("prestigio", 0) or 0)
    if pts > 0 and item.get("legal"):
        _prestigio(p, pts)
    return neto


def comprar_reliquia(p, rid, precio=None):
    """Compra una pieza del catálogo en el mercado (para completar conjuntos o revender)."""
    d = reliquias_disponibles().get(str(rid))
    if not d:
        return None
    coste = int(precio) if precio is not None else valor_estimado(d)
    if not _pagar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=euros(coste))))
        return None
    item = obtener_reliquia(p, rid, origen="compra", legal=True)
    if item is not None:
        p.decir(tr(AJ.frase("frases_comprada", nombre=tr(item["nombre"]), euros=euros(coste))))
    return item


def _abrir_menu_exp(p, titulo, opciones):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = None

    def _hacer(fn):
        def _f():
            fn()
            if m is not None:
                m.refrescar(False)
        return _f

    ops = [Opcion(label, _hacer(fn), ayuda=ayuda) for label, fn, ayuda in opciones]
    m = Menu(app, titulo, ops)
    app.abrir(m)
    return m


def menu_reliquia(p, rid):
    """Menú de una reliquia: tasar, restaurar, coleccionar, donar o vender en cada canal."""
    app = getattr(p, "app", None)
    if app is None:
        return None
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return None
    m = None

    def opciones():
        actual = _buscar(est, rid)
        if actual is None:
            return [Opcion(tr("La reliquia ya no está en el inventario."), lambda: None,
                           ayuda=tr("Cierra este menú y vuelve al archivo.")),
                    Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el detalle de la reliquia."))]
        res = [Opcion(tr("{n} — {cat}, {epoca}").format(n=tr(actual["nombre"]), cat=tr(actual["categoria"]),
                                                        epoca=tr(actual["epoca"])),
                      lambda: None, ayuda=tr("Ficha de la pieza seleccionada.")),
               Opcion(tr("Estado: {e}, integridad {i}%, rareza {r}, contaminación {c}.").format(
                   e=estado_pieza(actual), i=actual["integridad"], r=tr(actual["rareza"]),
                   c=actual["contaminacion"]), lambda: None,
                   ayuda=tr("La autenticidad solo se conoce después de tasar.")),
               Opcion(tr("Tasar pieza ({euros})").format(euros=euros(AJ.entero("precio_tasacion"))),
                      lambda: tasar_reliquia(p, rid),
                      ayuda=tr("Cobra la tasa, revela si es auténtica o réplica y calcula su valor.")),
               Opcion(tr("Restaurar pieza ({euros})").format(euros=euros(AJ.entero("precio_restaurar"))),
                      lambda: restaurar_reliquia(p, rid),
                      ayuda=tr("Sube integridad, elimina contaminación y admite un número limitado de restauraciones.")),
               Opcion(tr("Guardar en colección privada"), lambda: guardar_en_coleccion(p, rid),
                      ayuda=tr("Mueve la pieza a tu colección; completar un conjunto da prestigio.")),
               Opcion(tr("Donar al museo"), lambda: donar_al_museo(p, rid),
                      ayuda=tr("Requiere pieza auténtica y tasada; da prestigio legal."))]
        for cid in canales_disponibles():
            c = _canal_def(cid)
            ok, motivo = canal_permitido(actual, cid)
            etiqueta = (tr("Vender en {canal} ({euros})").format(canal=tr(str(c.get("nombre", cid))),
                                                                  euros=euros(valor_estimado(actual, est)))
                        if ok else tr("No se puede vender en {canal}").format(canal=tr(str(c.get("nombre", cid)))))
            res.append(Opcion(etiqueta, (lambda cid=cid: vender_reliquia(p, rid, cid)) if ok else (lambda: None),
                              ayuda=motivo or tr("Prueba a vender la pieza en este canal.")))
        res.append(Opcion(tr("Volver"), lambda: _volver(p, app, m), ayuda=tr("Vuelve al archivo de reliquias.")))
        return res

    m = Menu(app, tr("Reliquia: {n}").format(n=tr(item["nombre"])), opciones)
    app.abrir(m)
    return m


def _volver(p, app, m):
    app.cerrar(m)
    menu_reliquias(p)


def menu_reliquias(p):
    """Menú accesible de archivo, colección y circulación de reliquias."""
    app = getattr(p, "app", None)
    if app is None:
        return None
    est = _est(p)
    m = None

    def opciones():
        res = [Opcion(tr("Inventario: {i}; colección: {c}; donadas: {d}; vendidas: {v}.").format(
            i=len(est.reliquias), c=len(est.coleccion), d=est.donadas, v=est.vendidas),
            lambda: None, ayuda=tr("Resumen del archivo de reliquias del protagonista."))]
        for item in est.reliquias:
            ok = "" if item.get("tasada") else " " + tr("(sin tasar)")
            res.append(Opcion(tr("{n}{t} — {cat}, integridad {i}%").format(
                n=tr(item.get("nombre", item.get("id", "?"))), t=ok, cat=tr(item.get("categoria", "?")),
                i=item.get("integridad", 0)),
                lambda rid=item.get("id"): menu_reliquia(p, rid),
                ayuda=tr("Abre la ficha para tasar, restaurar, guardar, donar o vender.")))
        if est.coleccion:
            res.append(Opcion(tr("Colección privada: {n} piezas").format(n=len(est.coleccion)),
                              lambda: None, ayuda=tr("Las piezas guardadas completan conjuntos y suman prestigio.")))
        res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el archivo de reliquias.")))
        return res

    m = Menu(app, tr("Archivo y circulación de reliquias ({n})").format(n=len(est.reliquias)), opciones)
    app.abrir(m)
    return m


@registrar
class ExpedicionReliquias(Subsistema):
    nombre = "expedicion_reliquias"

    def si(self):
        try:
            activo = bool(self.p.cfg["expedicion_reliquias"])
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "expedicion_reliquias")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        try:
            tipos = {str(x).lower() for x in AJ("tipos_lugar")}
        except (KeyError, TypeError):
            tipos = {"museo", "cementerio", "ruinas", "cripta", "monumento", "empenos", "descampado"}
        tipo = str(getattr(l, "tipo", "") or "").lower()
        lid = str(l.id).lower()
        es_recinto = tipo in tipos or lid in ("museo", "cementerio", "cripta")
        if not es_recinto:
            try:
                from . import museos
                es_recinto = museos.museo(l) is not None or museos.cementerio(l) is not None
            except Exception:
                es_recinto = False
        if not es_recinto:
            return []
        return [Opcion(tr("Reliquias: tasación, restauración y venta"), lambda: menu_reliquias(p),
                       ayuda=tr("Gestiona tasación, restauración, colección privada, donación al museo y venta."))]

    def al_extraer(self, piezas, sitio_id=""):
        return al_extraer(self.p, piezas, sitio_id=sitio_id)

    def opciones_expedicion(self, p=None):
        p = p or self.p
        if not self.si():
            return []
        est = _est(p)
        if not est.reliquias:
            return []
        return [Opcion(tr("Revisar reliquias halladas ({n})").format(n=len(est.reliquias)),
                       lambda: menu_reliquias(p),
                       ayuda=tr("Tasa, restaura o vende las piezas recuperadas en la expedición."))]