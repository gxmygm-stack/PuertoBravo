"""Planificador de eventos globales multifase y bus abierto de reputación entre facciones.

- Eventos multifase: cualquier mod puede definir una lista libre de fases (por ejemplo:
  indicio -> brote -> respuesta -> reconstruccion -> cierre) y avanzarlas de forma persistente.
- Bus de facciones: grafo abierto sin lista fija; modificar la reputación de una facción propaga
  automáticamente efectos a aliados y rivales configurados.
- Se conecta al evento diario del juego para avanzar los eventos activos y avisar de cada fase.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("mundo_eventos_facciones", {
    "propagacion_aliado_pct": 50,
    "propagacion_rival_pct": 50,
}, {
    "fases_defecto": ["indicio", "brote", "respuesta", "reconstruccion", "cierre"],
})

_RELACIONES = {}  # faccion -> {"aliados": [...], "rivales": [...]}


def configurar_relaciones_facciones(mapa):
    """Permite a datos o mods registrar relaciones (dict o lista de entradas con id)."""
    if isinstance(mapa, list):
        for rel in mapa:
            if isinstance(rel, dict) and rel.get("id"):
                fac = str(rel["id"])
                _RELACIONES[fac] = {
                    "aliados": [str(x) for x in (rel.get("aliados") or []) if str(x) != fac],
                    "rivales": [str(x) for x in (rel.get("rivales") or []) if str(x) != fac],
                }
        return
    if not isinstance(mapa, dict):
        return
    for fac, rel in mapa.items():
        sfac = str(fac)
        if isinstance(rel, dict):
            _RELACIONES[sfac] = {
                "aliados": [str(x) for x in (rel.get("aliados") or []) if str(x) != sfac],
                "rivales": [str(x) for x in (rel.get("rivales") or []) if str(x) != sfac],
            }


def configurar(datos):
    """Carga las relaciones de facciones declaradas en los datos del juego o de un mod."""
    if hasattr(datos, "get"):
        configurar_relaciones_facciones(datos.get("relaciones_facciones") or [])
    return len(_RELACIONES)


def iniciar_evento(p, evento_id, fases=None):
    """Inicia un evento global en su primera fase."""
    ident = str(evento_id or "").strip()
    if not ident:
        return False
    lista = list(fases) if fases else list(AJ.lista("fases_defecto"))
    if not lista:
        return False
    evs = dict(p.j.mundo_eventos_facciones.eventos_activos)
    evs[ident] = {"fases": lista, "indice": 0, "fase": lista[0], "cerrado": False}
    p.j.mundo_eventos_facciones.eventos_activos = evs
    return True


def avanzar_evento(p, evento_id):
    """Avanza un evento activo a la siguiente fase; si llega al final lo marca cerrado."""
    ident = str(evento_id or "").strip()
    evs = dict(p.j.mundo_eventos_facciones.eventos_activos)
    ev = dict(evs.get(ident) or {})
    if not ev or ev.get("cerrado"):
        return ""
    fases = list(ev.get("fases") or [])
    if not fases:
        return ""
    idx = int(ev.get("indice", 0)) + 1
    if idx >= len(fases):
        ev["cerrado"] = True
        ev["indice"] = max(0, len(fases) - 1)
    else:
        ev["indice"] = idx
        ev["fase"] = fases[idx]
    evs[ident] = ev
    p.j.mundo_eventos_facciones.eventos_activos = evs
    return ev.get("fase", "")


def ajustar_reputacion(p, faccion, delta, propagar=True):
    """Actualiza la reputación de una facción arbitraria y propaga a aliados/rivales."""
    fac = str(faccion or "").strip()
    if not fac:
        return 0
    rep = dict(p.j.mundo_eventos_facciones.reputacion)
    d = int(delta)
    rep[fac] = int(rep.get(fac, 0)) + d
    if propagar and fac in _RELACIONES:
        rel = _RELACIONES[fac]
        da = int(round(d * AJ("propagacion_aliado_pct") / 100.0))
        dr = -int(round(d * AJ("propagacion_rival_pct") / 100.0))
        for ali in dict.fromkeys(rel.get("aliados", [])):
            rep[ali] = int(rep.get(ali, 0)) + da
        for riv in dict.fromkeys(rel.get("rivales", [])):
            rep[riv] = int(rep.get(riv, 0)) + dr
    p.j.mundo_eventos_facciones.reputacion = rep
    return rep[fac]


def eventos_activos_abiertos(p):
    """Devuelve solo los eventos globales que siguen sin cerrarse."""
    return {k: v for k, v in (p.j.mundo_eventos_facciones.eventos_activos or {}).items() if not v.get("cerrado")}


@registrar
class MundoEventosFacciones(Subsistema):
    nombre = "mundo_eventos_facciones"

    def si(self):
        return bool(self.p.cfg["mundo_eventos_facciones"]) and contenido.permite(
            self.p, "mundo_eventos_facciones")

    def activo(self, p=None):
        return self.si()

    def conectar(self, eventos):
        if self.si():
            eventos.escuchar("dia_nuevo", self._al_dia)

    def _al_dia(self, dia=None):
        if not self.si():
            return
        p = self.p
        for ident in list(eventos_activos_abiertos(p).keys()):
            antes = (p.j.mundo_eventos_facciones.eventos_activos.get(ident) or {}).get("fase", "")
            fase = avanzar_evento(p, ident)
            if fase and fase != antes and hasattr(p, "decir"):
                p.decir(tr("Evento global «{evento}»: nueva fase «{fase}».").format(
                    evento=ident, fase=fase))