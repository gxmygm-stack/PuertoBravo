"""Inventario unificado: contenedores genéricos, metadatos de artículo, transferencia y efectos.

- Permite a cualquier módulo o mod guardar, consultar, transferir y consumir artículos con metadatos
  libres (categoría, peso, durabilidad, legalidad, efectos) en cualquier contenedor (sin lista fija).
- Incluye aplicación de efectos genéricos (salud, hambre, energía, etc.) sin acoplar a un oficio.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("inventario_comun", {
    "peso_max_defecto": 50,
}, {
    "frases_guardar": ["Guardas {n} × {item} en «{cont}»."],
    "frases_transferir": ["Mueves {n} × {item} de «{orig}» a «{dest}»."],
    "frases_usar": ["Usas {item} y aplicas sus efectos."],
})

_EFECTOS_DEF = {}


def registrar_articulos(lista):
    """Registra definiciones de artículos y sus efectos desde datos o mods."""
    for it in (lista or []):
        if isinstance(it, dict) and it.get("id"):
            _EFECTOS_DEF[str(it["id"])] = it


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
    return True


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
        if hasattr(p.j, attr) and isinstance(delta, (int, float)):
            setattr(p.j, attr, getattr(p.j, attr) + delta)
    if hasattr(p, "decir"):
        p.decir(tr(AJ.frase("frases_usar", item=item_id)))
    return True


@registrar
class InventarioComun(Subsistema):
    nombre = "inventario_comun"

    def activo(self, p):
        return bool(contenido.disponible(p, "inventario_comun")) and bool(getattr(p.cfg, "inventario_comun", True))


def peso_en(p, contenedor):
    """Calcula el peso total de los artículos almacenados en un contenedor."""
    total = 0.0
    for ident, ent in (_contenedores(p).get(str(contenedor), {}) or {}).items():
        definicion = _EFECTOS_DEF.get(ident, {})
        meta = ent.get("meta") or {}
        peso_u = float(meta.get("peso", definicion.get("peso", 0)) or 0)
        total += peso_u * int(ent.get("cantidad", 0))
    return round(total, 2)
