"""Encuentros de guardianes subterráneos: patrullas, enjambres, debilidades, jefes por fases y retirada.

- Modela amenazas propias de interiores subterráneos (patrulla, emboscada, enjambre, guardián no humano
  y jefe con múltiples fases) escaladas según la profundidad de la sala.
- Soporta debilidades genéricas (luz, fuego, sonido), vínculo con trampas, retirada táctica y botín.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_guardias", {
    "vida_base_jefe": 80,
    "escala_profundidad": 20,
    "dano_ataque": 20,
    "bonus_debilidad": 15,
    "dano_retirada": 8,
}, {
    "frases_encuentro": ["Encuentro en profundidad {prof}: aparece «{tipo}» (vida {vida})."],
    "frases_golpe": ["Atacas a «{tipo}» e infliges {dano} de daño. Vida restante: {vida}."],
    "frases_fase": ["El jefe cambia a la fase {fase}: sus ataques se vuelven más rápidos."],
    "frases_victoria": ["Derrotas a «{tipo}» y aseguras el botín de la cámara."],
    "frases_retirada": ["Te retiras del encuentro sufriendo {dano} de daño leve."],
})

PERFILES = {
    "patrulla": {"nombre": "patrulla de guardia", "debilidad": "sonido", "botin": ["llave_antigua"]},
    "enjambre": {"nombre": "enjambre subterráneo", "debilidad": "fuego", "botin": ["resina_oscura"]},
    "guardian": {"nombre": "guardián de piedra", "debilidad": "luz", "botin": ["emblema_bronce"]},
    "jefe": {"nombre": "jefe de la cámara", "debilidad": "luz", "botin": ["reliquia_mayor"]},
}


def _est(p):
    return p.j.expedicion_guardias


_PERFILES_MOD = {}


def registrar_perfiles(lista):
    """Permite añadir o sustituir perfiles de guardián desde datos o mods."""
    for it in (lista or []):
        if isinstance(it, dict) and it.get("id"):
            _PERFILES_MOD[str(it["id"])] = it


def _perfil_cfg(perfil):
    if perfil in _PERFILES_MOD:
        return _PERFILES_MOD[perfil]
    return PERFILES.get(perfil)


def iniciar_encuentro(p, perfil="guardian", profundidad=1):
    """Abre un encuentro escalado por profundidad."""
    if _perfil_cfg(perfil) is None:
        return False
    est = _est(p)
    prof = max(1, int(profundidad))
    vida = AJ.entero("vida_base_jefe") + (prof - 1) * AJ.entero("escala_profundidad")
    est.encuentro_activo = perfil
    est.jefe_vida = vida
    est.jefe_fase = 1
    p.decir(tr(AJ.frase("frases_encuentro", prof=prof, tipo=tr(_perfil_cfg(perfil)["nombre"]), vida=vida)))
    return True


def atacar_encuentro(p, usando=""):
    """Golpea al enemigo activo aplicando bonus si se explota su debilidad (luz, fuego, sonido)."""
    est = _est(p)
    if not est.encuentro_activo:
        return []
    perfil = _perfil_cfg(est.encuentro_activo)
    dano = AJ.entero("dano_ataque")
    if usando and usando == perfil["debilidad"]:
        dano += AJ.entero("bonus_debilidad")
    est.jefe_vida = max(0, int(est.jefe_vida) - dano)
    if est.jefe_vida > 0 and est.jefe_vida <= AJ.entero("vida_base_jefe") // 2 and int(est.jefe_fase) == 1:
        est.jefe_fase = 2
        p.decir(tr(AJ.frase("frases_fase", fase=2)))
    if est.jefe_vida == 0:
        botin = list(perfil["botin"])
        est.derrotados = int(est.derrotados) + 1
        nombre = tr(perfil["nombre"])
        est.encuentro_activo = ""
        p.decir(tr(AJ.frase("frases_victoria", tipo=nombre)))
        return botin
    p.decir(tr(AJ.frase("frases_golpe", tipo=tr(perfil["nombre"]), dano=dano, vida=est.jefe_vida)))
    return []


def retirarse_encuentro(p):
    """Permite abandonar un encuentro que supera al jugador."""
    est = _est(p)
    if not est.encuentro_activo:
        return False
    dano = AJ.entero("dano_retirada")
    est.encuentro_activo = ""
    est.jefe_vida = 0
    est.retiradas = int(est.retiradas) + 1
    p.j.salud = max(0, int(getattr(p.j, "salud", 100)) - dano)
    p.decir(tr(AJ.frase("frases_retirada", dano=dano)))
    return True


def menu_guardias(p):
    """Menú accesible de encuentros subterráneos."""
    while True:
        est = _est(p)
        m = Menu(tr("Guardianes y encuentros subterráneos"), [
            Opcion("1", tr("Iniciar encuentro con guardián")),
            Opcion("2", tr("Atacar usando luz")),
            Opcion("3", tr("Retirarse del encuentro")),
            Opcion("0", tr("Volver")),
        ])
        el = p.elegir(m)
        if el == "1":
            iniciar_encuentro(p, "jefe", 2)
        elif el == "2":
            atacar_encuentro(p, "luz")
        elif el == "3":
            retirarse_encuentro(p)
        else:
            break


@registrar
class ExpedicionGuardias(Subsistema):
    nombre = "expedicion_guardias"

    def activo(self, p):
        return bool(contenido.disponible(p, "expedicion_guardias")) and bool(getattr(p.cfg, "expedicion_guardias", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        if tipo not in ("cementerio", "ruinas", "descampado"):
            return []
        return [Opcion(tr("Guardianes y encuentros subterráneos"), lambda: menu_guardias(p),
                       ayuda=tr("Patrullas, enjambres, debilidades (luz/fuego/sonido), jefes por fases y retirada."))]
