"""Inventario unificado: contenedores genéricos, metadatos de artículo, transferencia y efectos.

- Permite a cualquier módulo o mod guardar, consultar, transferir y consumir artículos con metadatos
  libres (categoría, peso, durabilidad, legalidad, efectos) en cualquier contenedor (sin lista fija).
- Incluye aplicación de efectos genéricos (salud, hambre, energía, etc.) sin acoplar a un oficio.
- Se integra en el menú Inventario del móvil y registra los artículos declarados por datos/mods.
"""
import json

from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("inventario_comun", {
    "peso_max_defecto": 50,
}, {
    "frases_guardar": ["Guardas {n} × {item} en «{cont}»."],
    "frases_transferir": ["Mueves {n} × {item} de «{orig}» a «{dest}»."],
    "frases_usar": ["Usas {item} y aplicas sus efectos."],
})

_EFECTOS_DEF = {}
_LIMITES = {
    "salud": (1.0, 100.0),
    "hambre": (0.0, 100.0),
    "energia": (0.0, 100.0),
    "sueno": (0.0, 100.0),
    "animo": (-100.0, 100.0),
    "calor": (0.0, 100.0),
}


def registrar_articulos(lista):
    """Registra definiciones de artículos y sus efectos desde datos o mods."""
    for it in (lista or []):
        if not isinstance(it, dict) or not it.get("id"):
            continue
        definicion = dict(it)
        efectos = definicion.get("efectos")
        if isinstance(efectos, str):
            try:
                efectos = json.loads(efectos) if efectos.strip() else {}
            except (TypeError, ValueError):
                efectos = {}
        definicion["efectos"] = dict(efectos) if isinstance(efectos, dict) else {}
        _EFECTOS_DEF[str(definicion["id"])] = definicion


def configurar(datos):
    """Carga las definiciones de artículos del paquete de datos del juego o de un mod."""
    if hasattr(datos, "get"):
        registrar_articulos(datos.get("articulos_inventario") or [])
    return len(_EFECTOS_DEF)


def _contenedores(p):
    return dict(p.j.inventario_comun.contenedores)


def _guardar_contenedores(p, conts):
    p.j.inventario_comun.contenedores = conts


def anadir(p, contenedor, item_id, cantidad=1, meta=None):
    """Añade unidades de un artículo a un contenedor arbitrario."""
    cont = str(contenedor or "bolsa").strip()
    ident = str(item_id or "").strip()
    try:
        cant = int(cantidad)
    except (TypeError, ValueError):
        return False
    if not ident or cant <= 0:
        return False
    conts = _contenedores(p)
    c = dict(conts.get(cont, {}))
    entrada = dict(c.get(ident, {"cantidad": 0, "meta": {}}))
    entrada["cantidad"] = int(entrada.get("cantidad", 0)) + cant
    if isinstance(meta, dict):
        entrada["meta"] = {**entrada.get("meta", {}), **meta}
    c[ident] = entrada
    conts[cont] = c
    _guardar_contenedores(p, conts)
    if hasattr(p, "decir"):
        nombre = str((_EFECTOS_DEF.get(ident) or {}).get("nombre") or ident)
        p.decir(tr(AJ.frase("frases_guardar", n=cant, item=nombre, cont=cont)))
    return True


def cantidad_en(p, contenedor, item_id):
    """Devuelve cuántas unidades existen en el contenedor indicado."""
    conts = _contenedores(p)
    return int(conts.get(str(contenedor), {}).get(str(item_id), {}).get("cantidad", 0))


def transferir(p, origen, destino, item_id, cantidad=1):
    """Mueve unidades entre dos contenedores cualesquiera."""
    try:
        cant = int(cantidad)
    except (TypeError, ValueError):
        return False
    if cant <= 0 or cantidad_en(p, origen, item_id) < cant:
        return False
    conts = _contenedores(p)
    c_orig = dict(conts[str(origen)])
    ent = dict(c_orig[str(item_id)])
    meta = dict(ent.get("meta", {}))
    ent["cantidad"] = int(ent["cantidad"]) - cant
    if ent["cantidad"] <= 0:
        del c_orig[str(item_id)]
    else:
        c_orig[str(item_id)] = ent
    conts[str(origen)] = c_orig
    _guardar_contenedores(p, conts)
    anadir(p, destino, item_id, cant, meta)
    if hasattr(p, "decir"):
        nombre = str((_EFECTOS_DEF.get(str(item_id)) or {}).get("nombre") or item_id)
        p.decir(tr(AJ.frase("frases_transferir", n=cant, item=nombre,
                            orig=str(origen), dest=str(destino))))
    return True


def _aplicar_efecto(jugador, attr, delta):
    if not hasattr(jugador, attr) or not isinstance(delta, (int, float)):
        return
    actual = getattr(jugador, attr)
    if not isinstance(actual, (int, float)):
        return
    nuevo = actual + delta
    if attr in _LIMITES:
        minimo, maximo = _LIMITES[attr]
        nuevo = max(minimo, min(maximo, nuevo))
    setattr(jugador, attr, nuevo)


def usar(p, contenedor, item_id):
    """Consume una unidad y aplica sus efectos numéricos sobre los atributos del jugador."""
    if cantidad_en(p, contenedor, item_id) < 1:
        return False
    conts = _contenedores(p)
    c = dict(conts[str(contenedor)])
    ent = dict(c[str(item_id)])
    meta = dict(ent.get("meta", {}))
    definicion = _EFECTOS_DEF.get(str(item_id), {})
    efectos = {**definicion.get("efectos", {}), **meta.get("efectos", {})}
    ent["cantidad"] = int(ent["cantidad"]) - 1
    if ent["cantidad"] <= 0:
        del c[str(item_id)]
    else:
        c[str(item_id)] = ent
    conts[str(contenedor)] = c
    _guardar_contenedores(p, conts)
    for attr, delta in efectos.items():
        _aplicar_efecto(p.j, attr, delta)
    if hasattr(p, "decir"):
        nombre = str(definicion.get("nombre") or meta.get("nombre") or item_id)
        p.decir(tr(AJ.frase("frases_usar", item=nombre)))
    return True


def peso_en(p, contenedor):
    """Calcula el peso total de los artículos almacenados en un contenedor."""
    total = 0.0
    for ident, ent in (_contenedores(p).get(str(contenedor), {}) or {}).items():
        definicion = _EFECTOS_DEF.get(ident, {})
        meta = ent.get("meta") or {}
        try:
            peso_u = float(meta.get("peso", definicion.get("peso", 0)) or 0)
        except (TypeError, ValueError):
            peso_u = 0.0
        total += peso_u * int(ent.get("cantidad", 0))
    return round(total, 2)


def _resumen_contenedor(p, cont):
    items = _contenedores(p).get(cont) or {}
    unidades = sum(int(ent.get("cantidad", 0)) for ent in items.values())
    return tr("{cont}: {n} unidades, {peso} kg").format(
        cont=cont, n=unidades, peso=peso_en(p, cont))


def _menu_contenedor(p, cont, volver):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = [None]

    def _hacer(fn):
        def _f():
            fn()
            if m[0] is not None:
                m[0].refrescar(False)
        return _f

    ops = []
    items = _contenedores(p).get(cont) or {}
    for ident, ent in sorted(items.items()):
        definicion = _EFECTOS_DEF.get(ident, {})
        nombre = str(definicion.get("nombre") or ident)
        cantidad = int(ent.get("cantidad", 0))
        efectos = {**(definicion.get("efectos") or {}), **((ent.get("meta") or {}).get("efectos") or {})}
        legal = (ent.get("meta") or {}).get("legal", definicion.get("legal", True))
        detalle = tr("Usar {item} ×{n}").format(item=nombre, n=cantidad)
        ops.append(Opcion(detalle, _hacer(lambda i=ident: usar(p, cont, i)),
                          ayuda=tr("Consume una unidad y aplica sus efectos: {efectos}.").format(
                              efectos=", ".join(sorted(efectos.keys())) or tr("ninguno"))))
        if cont != "bolsa":
            ops.append(Opcion(tr("Mover {item} ×{n} a bolsa").format(item=nombre, n=cantidad),
                              _hacer(lambda i=ident: transferir(p, cont, "bolsa", i, 1)),
                              ayuda=tr("Pasa una unidad de «{cont}» a tu bolsa. Legalidad: {legal}.").format(
                                  cont=cont, legal=tr("legal") if legal else tr("ilegal"))))
    ops.append(Opcion(tr("Volver"), volver, ayuda=tr("Vuelve a la lista de contenedores.")))
    m[0] = Menu(app, tr("Contenedor: {cont}").format(cont=cont), ops)
    app.abrir(m[0])
    return m[0]


def _menu_contenedores(p):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = [None]

    def _abrir_cont(cont):
        return lambda: _menu_contenedor(p, cont, lambda: m[0].refrescar(False))

    ops = []
    for cont in sorted(_contenedores(p).keys()):
        ops.append(Opcion(_resumen_contenedor(p, cont), _abrir_cont(cont),
                          ayuda=tr("Consulta y usa los artículos guardados en «{cont}».").format(cont=cont)))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m[0]), ayuda=tr("Cierra el inventario común.")))
    m[0] = Menu(app, tr("Inventario común"), ops)
    app.abrir(m[0])
    return m[0]


def menu_inventario_comun(p):
    """Abre el menú de contenedores del inventario común."""
    return _menu_contenedores(p)


@registrar
class InventarioComun(Subsistema):
    nombre = "inventario_comun"

    def si(self):
        return bool(self.p.cfg["inventario_comun"]) and contenido.permite(self.p, "inventario_comun")

    def activo(self, p=None):
        return self.si()

    def opciones_inventario(self, Opcion_, refrescar):
        if not self.si():
            return []
        p = self.p
        conts = _contenedores(p)
        total = sum(int(ent.get("cantidad", 0)) for items in conts.values() for ent in items.values())
        return [Opcion_(tr("Inventario común: {n} unidades en {c} contenedores").format(
                            n=total, c=len(conts)),
                        lambda: menu_inventario_comun(p),
                        ayuda=tr("Consulta, usa y mueve artículos guardados en contenedores genéricos."))]