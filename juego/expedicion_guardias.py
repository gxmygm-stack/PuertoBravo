"""Encuentros de guardianes subterráneos: patrullas, enjambres, debilidades, jefes por fases y retirada.

- Catálogo declarativo de perfiles en evolucion.json (sección «guardias_expedicion») y tabla de
  botines propia (sección «botines_guardia»), ampliable por mods.
- Enemigos humanos, animales, enjambres, constructos y no muertos con debilidades (luz, fuego,
  sonido...), vida y daño escalados por profundidad, fases de jefe con contraataque creciente,
  botín por tirada y posibilidad de retirada táctica cuando el combate no es favorable.
- Ganchos para el motor de expedición: al_entrar_sala, bloquea_registro, al_ruido y opciones_sala,
  además de opciones_expedicion para el menú de exploración.
"""
import random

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
    "mitigacion_debilidad_pct": 50,
    "umbral_salud_retirada": 30,
    "bonus_fase_pct": 25,
    "umbral_alerta": 60,
}, {
    "frases_encuentro": ["Encuentro en profundidad {prof}: aparece «{tipo}» (vida {vida})."],
    "frases_golpe": ["Atacas a «{tipo}» e infliges {dano} de daño. Vida restante: {vida}."],
    "frases_contraataque": ["«{tipo}» contraataca y te causa {dano} de daño."],
    "frases_fase": ["El jefe cambia a la fase {fase}: sus ataques se vuelven más rápidos."],
    "frases_victoria": ["Derrotas a «{tipo}» y aseguras el botín de la cámara: {botin}."],
    "frases_retirada": ["Te retiras del encuentro sufriendo {dano} de daño leve."],
    "frases_sin_encuentro": ["No hay ningún encuentro activo."],
    "frases_recomendar_retirada": ["El encuentro pinta mal: tus heridas no aguantarán otro intercambio de golpes."],
    "frases_alerta": ["El ruido de las trampas alerta a los guardianes: «{tipo}» va a tu encuentro."],
    "frases_bloquea": ["No puedes registrar la sala mientras haya un guardián en pie."],
    "frases_guardia_sala": ["Al entrar en la sala, «{tipo}» te corta el paso."],
    "tipos_guardia": ["patrulla", "emboscada", "enjambre", "guardian", "jefe"],
    "debilidades_validas": ["luz", "fuego", "sonido", "agua", "humo"],
    "tipos_lugar": ["museo", "cementerio", "ruinas", "cripta", "monumento", "descampado"],
})

DEBILIDADES_VALIDAS = ("luz", "fuego", "sonido", "agua", "humo")
TIPOS_GUARDIA = ("patrulla", "emboscada", "enjambre", "guardian", "jefe")

PERFILES = {
    "patrulla": {"id": "patrulla", "nombre": "Patrulla de guardia", "tipo": "patrulla", "naturaleza": "humano",
                 "debilidades": ["sonido"], "vida_base": 45, "escala_vida": 10, "dano": 8, "escala_dano": 2,
                 "fases": 1, "botin": ["llave_antigua"], "sala": "", "ayuda": "Ronda hostil que responde al ruido."},
    "enjambre": {"id": "enjambre", "nombre": "Enjambre subterráneo", "tipo": "enjambre", "naturaleza": "enjambre",
                 "debilidades": ["fuego"], "vida_base": 35, "escala_vida": 8, "dano": 6, "escala_dano": 1,
                 "fases": 1, "botin": ["resina_oscura"], "sala": "", "ayuda": "Masa de insectos que teme al fuego."},
    "guardian": {"id": "guardian", "nombre": "Guardián de piedra", "tipo": "guardian", "naturaleza": "constructo",
                 "debilidades": ["luz"], "vida_base": 70, "escala_vida": 20, "dano": 10, "escala_dano": 2,
                 "fases": 2, "botin": ["emblema_bronce"], "sala": "camara_central",
                 "ayuda": "Centinela inmóvil que despierta al pisar la cámara."},
    "jefe": {"id": "jefe", "nombre": "Jefe de la cámara", "tipo": "jefe", "naturaleza": "no_muerto",
             "debilidades": ["luz", "fuego"], "vida_base": 80, "escala_vida": 20, "dano": 14, "escala_dano": 3,
             "fases": 3, "botin": ["reliquia_mayor"], "sala": "", "ayuda": "Señor del recinto, con varias fases."},
}

BOTINES = {
    "llave_antigua": {"id": "llave_antigua", "nombre": "Llave antigua", "prob": 100, "valor": 40},
    "resina_oscura": {"id": "resina_oscura", "nombre": "Resina oscura", "prob": 100, "valor": 25},
    "emblema_bronce": {"id": "emblema_bronce", "nombre": "Emblema de bronce", "prob": 80, "valor": 120},
    "reliquia_mayor": {"id": "reliquia_mayor", "nombre": "Reliquia mayor", "prob": 100, "valor": 320},
}
_PERFILES_MOD = {}
_BOTINES_MOD = {}


def _est(p):
    return p.j.expedicion_guardias


def configurar(d):
    """Carga catálogos declarativos de datos y mods (llamado en mundo.configurar_modulos)."""
    _PERFILES_MOD.clear()
    _BOTINES_MOD.clear()
    for it in (d.get("guardias_expedicion") or []):
        if isinstance(it, dict) and it.get("id"):
            _PERFILES_MOD[str(it["id"])] = it
    for it in (d.get("botines_guardia") or []):
        if isinstance(it, dict) and it.get("id"):
            _BOTINES_MOD[str(it["id"])] = it


def registrar_perfiles(lista):
    """Permite añadir o sustituir perfiles de guardián desde datos o mods."""
    for it in (lista or []):
        if isinstance(it, dict) and it.get("id"):
            _PERFILES_MOD[str(it["id"])] = it


def perfiles_disponibles():
    merged = {k: dict(v) for k, v in PERFILES.items()}
    merged.update(_PERFILES_MOD)
    return merged


def botines_disponibles():
    merged = {k: dict(v) for k, v in BOTINES.items()}
    merged.update(_BOTINES_MOD)
    return merged


def _debilidades(perfil):
    vals = perfil.get("debilidades")
    if isinstance(vals, str):
        vals = [vals]
    if not vals:
        vals = [perfil.get("debilidad")] if perfil.get("debilidad") else []
    return [str(x).strip().lower() for x in vals if str(x).strip()]


def _perfil_cfg(perfil):
    d = perfiles_disponibles().get(str(perfil))
    return d if d else None


def _numero(v, defecto=0):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return int(defecto)


def _tirada(azar, a=1, b=100):
    az = azar if azar is not None else random
    try:
        return int(az.randint(a, b))
    except Exception:
        return b


def _danar(p, dano, origen):
    dano = max(0, int(round(float(dano or 0))))
    if not dano:
        return 0
    salud = int(round(float(getattr(p.j, "salud", 100) or 0)))
    p.j.salud = max(0, salud - dano)
    heridas = getattr(getattr(p, "sis", None), "heridas", None)
    if heridas is not None and hasattr(heridas, "al_herido"):
        try:
            heridas.al_herido(dano, origen)
        except Exception:
            pass
    return dano


def _vida_encuentro(perfil, profundidad):
    base = perfil.get("vida_base")
    if base in (None, ""):
        base = AJ.entero("vida_base_jefe")
    escala = perfil.get("escala_vida")
    if escala in (None, ""):
        escala = AJ.entero("escala_profundidad")
    return max(1, _numero(base, AJ.entero("vida_base_jefe")) + (max(1, int(profundidad)) - 1) * _numero(escala, 0))


def _dano_enemigo(perfil, profundidad, fase):
    base = _numero(perfil.get("dano"), 10)
    escala = _numero(perfil.get("escala_dano"), 0)
    dano = base + (max(1, int(profundidad)) - 1) * escala
    fase = max(1, int(fase or 1))
    if fase > 1:
        dano = dano * (1.0 + AJ("bonus_fase_pct") / 100.0 * (fase - 1))
    return max(1, int(round(dano)))


def iniciar_encuentro(p, perfil="guardian", profundidad=1, sala="", azar=None):
    """Abre un encuentro escalado por profundidad; los guardianes de sala pueden saltar solos."""
    cfg = _perfil_cfg(perfil)
    if cfg is None:
        return False
    est = _est(p)
    if est.encuentro_activo:
        return False
    prof = max(1, int(profundidad or 1))
    vida = _vida_encuentro(cfg, prof)
    est.encuentro_activo = str(perfil)
    est.encuentro_prof = prof
    est.encuentro_sala = str(sala or cfg.get("sala") or "")
    est.jefe_vida = vida
    est.jefe_max = vida
    est.jefe_fase = 1
    est.stats = dict(est.stats)
    est.stats["encuentros"] = int(est.stats.get("encuentros", 0)) + 1
    p.decir(tr(AJ.frase("frases_encuentro", prof=prof, tipo=tr(str(cfg.get("nombre", perfil))), vida=vida)))
    return True


def debilidad_usada(perfil, usando):
    return str(usando or "").strip().lower() in _debilidades(perfil)


def _fase_objetivo(perfil, vida, vida_max):
    fases = max(1, _numero(perfil.get("fases"), 1))
    if fases <= 1 or vida_max <= 0 or vida <= 0:
        return 1
    for fase in range(fases, 1, -1):
        if vida <= vida_max * (fases - fase + 1) / float(fases):
            # Con 3 fases: fase 3 por debajo de 1/3 y fase 2 por debajo de 2/3.
            return fase
    return 1


def _tirar_botin(perfil, azar=None):
    salida = []
    for bid in (perfil.get("botin") or []):
        d = botines_disponibles().get(str(bid)) or {}
        prob = _numero(d.get("prob"), 100)
        if prob >= 100 or _tirada(azar, 1, 100) <= prob:
            salida.append(str(bid))
    return salida


def _entregar_botin_expedicion(p, botin):
    """Si el motor de expedición está presente, deja las piezas en el botín pendiente."""
    if not botin:
        return
    exp = getattr(getattr(p, "j", None), "expedicion", None)
    if exp is not None and hasattr(exp, "botin_pendiente"):
        try:
            exp.botin_pendiente = list(exp.botin_pendiente) + list(botin)
        except Exception:
            pass


def atacar_encuentro(p, usando="", azar=None):
    """Golpea al enemigo activo: aplica debilidades, fases, contraataque y suelta botín al vencer."""
    est = _est(p)
    if not est.encuentro_activo:
        p.decir(tr(AJ.frase("frases_sin_encuentro")))
        return []
    cfg = _perfil_cfg(est.encuentro_activo)
    if cfg is None:
        est.encuentro_activo = ""
        return []
    prof = max(1, int(est.encuentro_prof or 1))
    debil = debilidad_usada(cfg, usando)
    dano = AJ.entero("dano_ataque") + (AJ.entero("bonus_debilidad") if debil else 0)
    vida_antes = int(est.jefe_vida)
    est.jefe_vida = max(0, vida_antes - dano)
    fase_obj = _fase_objetivo(cfg, est.jefe_vida, int(est.jefe_max or vida_antes))
    if est.jefe_vida > 0 and fase_obj > int(est.jefe_fase):
        est.jefe_fase = fase_obj
        p.decir(tr(AJ.frase("frases_fase", fase=fase_obj)))
    if est.jefe_vida == 0:
        botin = _tirar_botin(cfg, azar=azar)
        est.derrotados = int(est.derrotados) + 1
        creado, sala_enc = str(est.encuentro_activo), str(est.encuentro_sala or "")
        clave = f"{creado}@{sala_enc}" if sala_enc else creado
        est.guardias_derrotados = list(est.guardias_derrotados) + [clave]
        est.stats = dict(est.stats)
        est.stats["jefes"] = int(est.stats.get("jefes", 0)) + (1 if _numero(cfg.get("fases"), 1) > 1 else 0)
        nombre = tr(str(cfg.get("nombre", est.encuentro_activo)))
        est.encuentro_activo = ""
        est.jefe_fase = 1
        est.encuentro_sala = ""
        _entregar_botin_expedicion(p, botin)
        nombres = ", ".join(tr(str((botines_disponibles().get(b) or {}).get("nombre", b))) for b in botin) or tr("nada")
        p.decir(tr(AJ.frase("frases_victoria", tipo=nombre, botin=nombres)))
        return botin
    p.decir(tr(AJ.frase("frases_golpe", tipo=tr(str(cfg.get("nombre", est.encuentro_activo))), dano=dano, vida=est.jefe_vida)))
    # Contraataque: menor si se explota una debilidad.
    contra = _dano_enemigo(cfg, prof, int(est.jefe_fase))
    if debil:
        contra = int(round(contra * (1.0 - AJ("mitigacion_debilidad_pct") / 100.0)))
    contra = max(1, contra)
    _danar(p, contra, f"guardian:{est.encuentro_activo}")
    p.decir(tr(AJ.frase("frases_contraataque", tipo=tr(str(cfg.get("nombre", est.encuentro_activo))), dano=contra)))
    if debe_retirarse(p):
        p.decir(tr(AJ.frase("frases_recomendar_retirada")))
    return []


def debe_retirarse(p):
    """True si, con la salud actual, el siguiente intercambio de golpes pone al jugador en riesgo."""
    est = _est(p)
    if not est.encuentro_activo:
        return False
    cfg = _perfil_cfg(est.encuentro_activo)
    if cfg is None:
        return False
    salud = int(round(float(getattr(p.j, "salud", 0) or 0)))
    umbral = AJ.entero("umbral_salud_retirada")
    if salud <= umbral:
        return True
    debil = bool(_debilidades(cfg))
    max_dano = AJ.entero("dano_ataque") + (AJ.entero("bonus_debilidad") if debil else 0)
    turnos = max(1, int(-(-int(est.jefe_vida) // max(1, max_dano))))
    contra = _dano_enemigo(cfg, int(est.encuentro_prof or 1), int(est.jefe_fase or 1))
    if debil:
        contra = int(round(contra * (1.0 - AJ("mitigacion_debilidad_pct") / 100.0)))
    dano_previsto = max(0, turnos - 1) * max(1, contra)
    return salud - dano_previsto <= umbral


def evaluar_encuentro(p):
    """Resumen numérico del encuentro activo para menús y decisiones de retirada."""
    est = _est(p)
    if not est.encuentro_activo:
        return {"activo": False, "puede_ganar": True, "dano_previsto": 0, "turnos": 0}
    cfg = _perfil_cfg(est.encuentro_activo) or {}
    debil = bool(_debilidades(cfg))
    max_dano = AJ.entero("dano_ataque") + (AJ.entero("bonus_debilidad") if debil else 0)
    turnos = max(1, int(-(-int(est.jefe_vida) // max(1, max_dano))))
    contra = _dano_enemigo(cfg, int(est.encuentro_prof or 1), int(est.jefe_fase or 1))
    if debil:
        contra = int(round(contra * (1.0 - AJ("mitigacion_debilidad_pct") / 100.0)))
    previsto = max(0, turnos - 1) * max(1, contra)
    return {"activo": True, "puede_ganar": not debe_retirarse(p), "dano_previsto": previsto, "turnos": turnos}


def retirarse_encuentro(p):
    """Permite abandonar un encuentro que supera al jugador con daño leve."""
    est = _est(p)
    if not est.encuentro_activo:
        p.decir(tr(AJ.frase("frases_sin_encuentro")))
        return False
    dano = AJ.entero("dano_retirada")
    est.encuentro_activo = ""
    est.jefe_vida = 0
    est.jefe_max = 0
    est.jefe_fase = 1
    est.encuentro_sala = ""
    est.retiradas = int(est.retiradas) + 1
    _danar(p, dano, "retirada_expedicion")
    p.decir(tr(AJ.frase("frases_retirada", dano=dano)))
    return True


def al_entrar_sala(p, sala_id, profundidad=1, azar=None):
    """Gancho del motor: si hay un guardián asignado a la sala y sigue en pie, salta el encuentro."""
    est = _est(p)
    if est.encuentro_activo:
        return False
    sala_id = str(sala_id or "")
    if not sala_id:
        return False
    for pid, cfg in perfiles_disponibles().items():
        if str(cfg.get("sala") or "") != sala_id:
            continue
        clave = f"{pid}@{sala_id}"
        if clave in est.guardias_derrotados:
            continue
        if iniciar_encuentro(p, pid, profundidad=profundidad, sala=sala_id, azar=azar):
            p.decir(tr(AJ.frase("frases_guardia_sala", tipo=tr(str(cfg.get("nombre", pid))))))
            return True
    return False


def bloquea_registro(p, sala_id=None):
    """True si el encuentro activo corresponde a un guardián de la sala que se intenta registrar."""
    est = _est(p)
    if not est.encuentro_activo:
        return False
    if sala_id is None or not est.encuentro_sala:
        return True
    return str(est.encuentro_sala) == str(sala_id)


def al_ruido(p, ruido, profundidad=1, azar=None):
    """Las trampas ruidosas alertan a los guardianes: acumula alerta y puede iniciar un encuentro."""
    est = _est(p)
    ruido = max(0, _numero(ruido, 0))
    if not ruido:
        return False
    est.alerta = min(100, int(est.alerta) + ruido)
    umbral = max(1, AJ.entero("umbral_alerta"))
    if est.encuentro_activo or int(est.alerta) < umbral:
        return False
    est.alerta = 0
    pid = "patrulla"
    perfil = _perfil_cfg(pid) or next(iter(perfiles_disponibles().values()), None)
    if perfil is None:
        return False
    if iniciar_encuentro(p, pid, profundidad=profundidad, azar=azar):
        p.decir(tr(AJ.frase("frases_alerta", tipo=tr(str(perfil.get("nombre", pid))))))
        return True
    return False


def opciones_sala(p, sala_id):
    """Opciones que el menú de expedición añade dentro de una sala con guardián."""
    est = _est(p)
    if est.encuentro_activo:
        return _opciones_combate(p)
    for pid, cfg in perfiles_disponibles().items():
        if str(cfg.get("sala") or "") != str(sala_id):
            continue
        clave = f"{pid}@{sala_id}"
        if clave in est.guardias_derrotados:
            continue
        return [Opcion(tr("Enfrentarse a {n}").format(n=tr(str(cfg.get("nombre", pid)))),
                       lambda pid=pid, sala_id=sala_id: iniciar_encuentro(p, pid, sala=sala_id),
                       ayuda=tr("Inicia el encuentro con el guardián que vigila esta sala."))]
    return []


def _opciones_combate(p):
    est = _est(p)
    cfg = _perfil_cfg(est.encuentro_activo) or {}
    res = [Opcion(tr("Encuentro: {n} — vida {v}/{m}, fase {f}").format(
        n=tr(str(cfg.get("nombre", est.encuentro_activo))), v=est.jefe_vida, m=est.jefe_max, f=est.jefe_fase),
        lambda: None, ayuda=tr("Estado actual del guardián que tienes delante."))]
    debil = _debilidades(cfg)
    if debil:
        etiqueta = ", ".join(tr(x) for x in debil)
        res.append(Opcion(tr("Atacar aprovechando su debilidad ({d})").format(d=etiqueta),
                          lambda: atacar_encuentro(p, debil[0]),
                          ayuda=tr("Golpea con su punto débil: más daño y contraataque reducido.")))
    res.append(Opcion(tr("Atacar sin aprovechar debilidades"), lambda: atacar_encuentro(p, ""),
                      ayuda=tr("Golpe básico: hace menos daño y recibes el contraataque completo.")))
    res.append(Opcion(tr("Retirarse del encuentro"), lambda: retirarse_encuentro(p),
                      ayuda=tr("Abandona el combate con una retirada controlada y daño leve.")))
    return res


def opciones_expedicion(p):
    """Opciones para el menú del motor de expedición cuando hay un encuentro activo."""
    if not _est(p).encuentro_activo:
        return []
    return _opciones_combate(p)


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


def menu_guardias(p):
    """Menú accesible de encuentros subterráneos con perfiles, combate y retirada."""
    app = getattr(p, "app", None)
    if app is None:
        return None
    est = _est(p)
    m = None

    def ops():
        if est.encuentro_activo:
            cfg = _perfil_cfg(est.encuentro_activo) or {}
            res = _opciones_combate(p)
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de guardianes.")))
            return res
        res = [Opcion(tr("Guardianes: sin encuentro activo. Derrotados: {n}.").format(n=est.derrotados),
                      lambda: None, ayuda=tr("Resumen de tu historial frente a guardianes subterráneos."))]
        for pid, cfg in perfiles_disponibles().items():
            deb = ", ".join(tr(x) for x in _debilidades(cfg)) or tr("ninguna")
            res.append(Opcion(tr("Enfrentarse a {n} (profundidad 1)").format(n=tr(str(cfg.get("nombre", pid)))),
                              lambda pid=pid: iniciar_encuentro(p, pid, 1),
                              ayuda=tr("Debilidad: {d}. {a}").format(d=deb, a=tr(str(cfg.get("ayuda", ""))))))
        res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de guardianes.")))
        return res

    m = Menu(app, tr("Guardianes y encuentros subterráneos"), ops)
    app.abrir(m)
    return m


@registrar
class ExpedicionGuardias(Subsistema):
    nombre = "expedicion_guardias"

    def si(self):
        try:
            activo = bool(self.p.cfg["expedicion_guardias"])
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "expedicion_guardias")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        try:
            tipos = {str(x).lower() for x in AJ("tipos_lugar")}
        except (KeyError, TypeError):
            tipos = {"museo", "cementerio", "ruinas", "cripta", "monumento", "descampado"}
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
        return [Opcion(tr("Guardianes y encuentros subterráneos"), lambda: menu_guardias(p),
                       ayuda=tr("Patrullas, enjambres, debilidades (luz/fuego/sonido), jefes por fases y retirada."))]

    def al_entrar_sala(self, sala_id, profundidad=1):
        return al_entrar_sala(self.p, sala_id, profundidad=profundidad) if self.si() else False

    def bloquea_registro(self, sala_id=None):
        return bloquea_registro(self.p, sala_id) if self.si() else False

    def al_ruido(self, ruido, profundidad=1):
        return al_ruido(self.p, ruido, profundidad=profundidad) if self.si() else False

    def opciones_sala(self, sala_id):
        return opciones_sala(self.p, sala_id) if self.si() else []

    def opciones_expedicion(self, p=None):
        p = p or self.p
        return opciones_expedicion(p) if self.si() else []