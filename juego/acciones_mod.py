"""Acciones declarativas de lugar para mods: botones, condiciones y efectos sin código Python.

- Los mods declaran en evolucion.json («acciones_mod») entradas con id, tipo_lugar, texto, ayuda,
  condicion_marca, coste_dinero, efectos (dinero/salud/etc.) y marca_salida.
- El subsistema las expone automáticamente mediante opciones_lugar(l) en oficios_jugados.py.
"""
from . import contenido
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

_ACCIONES = []


def registrar_acciones(lista):
    """Carga acciones declarativas desde evolucion.json o un mod externo."""
    _ACCIONES.clear()
    for it in (lista or []):
        if isinstance(it, dict) and it.get("id") and it.get("texto"):
            _ACCIONES.append(dict(it))


def acciones_para_lugar(p, tipo_lugar):
    """Devuelve las acciones declarativas elegibles para un tipo de lugar."""
    t = str(tipo_lugar or "").lower()
    marcas = p.j.acciones_mod.marcas
    res = []
    for a in _ACCIONES:
        if a.get("tipo_lugar") and str(a["tipo_lugar"]).lower() != t:
            continue
        req = a.get("condicion_marca")
        if req and not marcas.get(str(req)):
            continue
        res.append(a)
    return res


def ejecutar_accion(p, accion_id):
    """Ejecuta una acción declarativa aplicando coste, efectos numéricos y marca de salida."""
    a = next((x for x in _ACCIONES if x.get("id") == accion_id), None)
    if a is None:
        return False
    coste = int(a.get("coste_dinero", 0) or 0)
    dinero = int(getattr(p.j, "dinero", 0))
    if coste > 0 and dinero < coste:
        if hasattr(p, "decir"):
            p.decir(tr("No tienes suficiente dinero ({euros}).").format(euros=f"{coste} €"))
        return False
    if coste > 0:
        p.j.dinero = dinero - coste
    for attr, delta in (a.get("efectos") or {}).items():
        if hasattr(p.j, attr) and isinstance(delta, (int, float)):
            nuevo = getattr(p.j, attr) + delta
            if attr == "salud":
                nuevo = max(0, min(100, nuevo))
            setattr(p.j, attr, nuevo)
    salida = a.get("marca_salida")
    if salida:
        marcas = dict(p.j.acciones_mod.marcas)
        marcas[str(salida)] = True
        p.j.acciones_mod.marcas = marcas
    if hasattr(p, "decir") and a.get("mensaje"):
        p.decir(tr(str(a["mensaje"])))
    return True


@registrar
class AccionesMod(Subsistema):
    nombre = "acciones_mod"

    def activo(self, p):
        return bool(contenido.disponible(p, "acciones_mod")) and bool(getattr(p.cfg, "acciones_mod", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None:
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        return [
            Opcion(tr(str(a["texto"])), lambda aid=a["id"]: ejecutar_accion(p, aid),
                   ayuda=tr(str(a.get("ayuda", ""))))
            for a in acciones_para_lugar(p, tipo)
        ]
