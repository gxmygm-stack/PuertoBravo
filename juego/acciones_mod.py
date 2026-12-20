"""Acciones declarativas de lugar para mods: botones, condiciones y efectos sin código Python.

- Los mods declaran en evolucion.json («acciones_mod») entradas con id, tipo_lugar, texto, ayuda,
  condicion_marca, coste_dinero, efectos (dinero/salud/etc.) y marca_salida.
- El subsistema las expone automáticamente mediante opciones_lugar(l) en oficios_jugados.py.
- Los textos de las acciones son datos del mod y se muestran tal cual, sin entrar en el diccionario
  de traducciones del juego.
"""
import json

from . import contenido
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

_ACCIONES = []
_LIMITES = {
    "salud": (0.0, 100.0),
    "hambre": (0.0, 100.0),
    "energia": (0.0, 100.0),
    "sueno": (0.0, 100.0),
    "animo": (-100.0, 100.0),
    "calor": (0.0, 100.0),
}


def registrar_acciones(lista):
    """Carga acciones declarativas desde evolucion.json o un mod externo."""
    _ACCIONES.clear()
    for it in (lista or []):
        if isinstance(it, dict) and it.get("id") and it.get("texto"):
            accion = dict(it)
            efectos = accion.get("efectos")
            if isinstance(efectos, str):
                try:
                    efectos = json.loads(efectos) if efectos.strip() else {}
                except (TypeError, ValueError):
                    efectos = {}
            accion["efectos"] = dict(efectos) if isinstance(efectos, dict) else {}
            _ACCIONES.append(accion)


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


def ejecutar_accion(p, accion_id):
    """Ejecuta una acción declarativa aplicando coste, efectos numéricos y marca de salida."""
    a = next((x for x in _ACCIONES if x.get("id") == accion_id), None)
    if a is None:
        return False
    coste = int(a.get("coste_dinero", 0) or 0)
    if coste > 0 and not p.pagar(coste):
        return False
    for attr, delta in (a.get("efectos") or {}).items():
        _aplicar_efecto(p.j, attr, delta)
    salida = a.get("marca_salida")
    if salida:
        marcas = dict(p.j.acciones_mod.marcas)
        marcas[str(salida)] = True
        p.j.acciones_mod.marcas = marcas
    if hasattr(p, "decir") and a.get("mensaje"):
        p.decir(str(a["mensaje"]))
    return True


@registrar
class AccionesMod(Subsistema):
    nombre = "acciones_mod"

    def si(self):
        return bool(self.p.cfg["acciones_mod"]) and contenido.permite(self.p, "acciones_mod")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None:
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        return [
            Opcion(str(a["texto"]), lambda aid=a["id"]: ejecutar_accion(p, aid),
                   ayuda=str(a.get("ayuda", "")))
            for a in acciones_para_lugar(p, tipo)
        ]