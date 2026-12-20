"""Ciclo de vida completo de reliquias: tasación, restauración, colección, museo, subasta y mercado negro.

- Cada reliquia guarda categoría, época, rareza, integridad, fragilidad, autenticidad, contaminación,
  conjunto, procedencia y legalidad.
- Soporta tasación, restauración de integridad, guardado en colección privada, donación al museo
  (prestigio legal) y venta en subasta/coleccionista/mercado negro con fuente auditada «bajos_fondos».
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_reliquias", {
    "precio_tasacion": 30,
    "precio_restaurar": 45,
    "valor_base_comun": 90,
    "valor_base_rara": 210,
    "bonus_autentica_pct": 40,
    "prestigio_donacion": 5,
    "calor_mercado_negro": 6,
}, {
    "frases_anadir": ["Añades la reliquia «{id}» ({cat}, integridad {intg}%) al inventario de hallazgos."],
    "frases_tasar": ["Tasación completada para «{id}»: {estado}, valor estimado {euros}."],
    "frases_restaurar": ["Restauras «{id}»: integridad subida al {intg}%."],
    "frases_donar": ["Donas «{id}» al museo local y ganas {pts} puntos de prestigio."],
    "frases_coleccion": ["Guardas «{id}» en tu colección privada."],
    "frases_vender": ["Colocas «{id}» en {canal} por {euros}."],
    "frases_no_existe": ["No se encontró la reliquia indicada."],
})


def _est(p):
    return p.j.expedicion_reliquias


def _buscar(est, rid):
    for r in est.reliquias:
        if r.get("id") == rid:
            return r
    return None


def registrar_reliquia(p, rid, categoria="ceramica", epoca="antigua", rareza="comun",
                       integridad=60, fragilidad=40, autentica=True, contaminacion=0,
                       conjunto="", origen="sitio", legal=False):
    """Registra una nueva reliquia con todos sus metadatos de ciclo de vida."""
    est = _est(p)
    lista = list(est.reliquias)
    item = {
        "id": str(rid),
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
    }
    lista.append(item)
    est.reliquias = lista
    p.decir(tr(AJ.frase("frases_anadir", id=item["id"], cat=item["categoria"], intg=item["integridad"])))
    return item


def valor_estimado(item):
    """Calcula el valor económico según rareza, integridad y autenticidad."""
    base = AJ("valor_base_rara") if item.get("rareza") == "rara" else AJ("valor_base_comun")
    factor_int = max(0.25, float(item.get("integridad", 50)) / 100.0)
    val = base * factor_int
    if item.get("autentica"):
        val *= 1.0 + AJ("bonus_autentica_pct") / 100.0
    else:
        val *= 0.35
    return int(round(val))


def tasar_reliquia(p, rid):
    """Tasa una reliquia determinando su autenticidad y valor real."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        p.decir(tr(AJ.frase("frases_no_existe")))
        return 0
    coste = AJ.entero("precio_tasacion")
    if int(getattr(p.j, "dinero", 0)) < coste:
        return 0
    p.j.dinero = int(p.j.dinero) - coste
    item["tasada"] = True
    val = valor_estimado(item)
    estado = tr("auténtica") if item["autentica"] else tr("réplica")
    p.decir(tr(AJ.frase("frases_tasar", id=rid, estado=estado, euros=f"{val} €")))
    return val


def restaurar_reliquia(p, rid):
    """Mejora la integridad y limpia contaminación de una reliquia."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    coste = AJ.entero("precio_restaurar")
    if int(getattr(p.j, "dinero", 0)) < coste:
        return False
    p.j.dinero = int(p.j.dinero) - coste
    item["integridad"] = min(100, int(item["integridad"]) + 30)
    item["contaminacion"] = 0
    p.decir(tr(AJ.frase("frases_restaurar", id=rid, intg=item["integridad"])))
    return True


def guardar_en_coleccion(p, rid):
    """Pasa la reliquia a la colección privada."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.coleccion = list(est.coleccion) + [item]
    p.decir(tr(AJ.frase("frases_coleccion", id=rid)))
    return True


def donar_al_museo(p, rid):
    """Dona la reliquia al museo: sin dinero, pero aumenta el prestigio legal."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return False
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.donadas = int(est.donadas) + 1
    pts = AJ.entero("prestigio_donacion")
    p.j.prestigio = int(getattr(p.j, "prestigio", 0)) + pts
    p.decir(tr(AJ.frase("frases_donar", id=rid, pts=pts)))
    return True


def vender_reliquia(p, rid, canal="mercado_negro"):
    """Vende en subasta (si es legal) o en mercado negro/coleccionista con auditoría."""
    est = _est(p)
    item = _buscar(est, rid)
    if item is None:
        return 0
    if canal == "subasta" and not item.get("legal"):
        return 0
    if not str(canal or "").strip():
        return 0
    val = valor_estimado(item)
    est.reliquias = [x for x in est.reliquias if x.get("id") != rid]
    est.vendidas = int(est.vendidas) + 1
    origen = "oficios" if canal == "subasta" else "bajos_fondos"
    contenido.ingreso(p, origen, val)
    p.dar_dinero(val)
    if canal != "subasta" and hasattr(p.j, "calor"):
        p.j.calor = int(getattr(p.j, "calor", 0)) + AJ.entero("calor_mercado_negro")
    p.decir(tr(AJ.frase("frases_vender", id=rid, canal=canal, euros=f"{val} €")))
    return val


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


def menu_reliquias(p):
    """Menú accesible de gestión de reliquias."""
    est = _est(p)
    def _resumen():
        p.decir(tr("En inventario: {i}, en colección: {c}, donadas: {d}, vendidas: {v}.").format(
            i=len(est.reliquias), c=len(est.coleccion), d=est.donadas, v=est.vendidas))
    return _abrir_menu_exp(p, tr("Archivo y circulación de reliquias ({n})").format(n=len(est.reliquias)), [
        (tr("Ver resumen de colección ({c}) y donaciones ({d})").format(c=len(est.coleccion), d=est.donadas),
         _resumen,
         tr("Muestra piezas en inventario, colección privada, donadas y vendidas.")),
    ])


@registrar
class ExpedicionReliquias(Subsistema):
    nombre = "expedicion_reliquias"

    def si(self):
        return bool(self.p.cfg["expedicion_reliquias"]) and contenido.permite(self.p, "expedicion_reliquias")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        if tipo not in ("museo", "cementerio", "empenos", "ruinas"):
            return []
        return [Opcion(tr("Reliquias: tasación, restauración y venta"), lambda: menu_reliquias(p),
                       ayuda=tr("Gestiona tasación, restauración, colección privada, donación al museo y venta."))]
