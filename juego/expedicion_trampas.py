"""Trampas, mecanismos de puzle, equipo de exploración y estados de exposición subterránea.

- Catálogo declarativo de trampas, mecanismos y equipos en evolucion.json (secciones «trampas»,
  «mecanismos_expedicion» y «equipos_expedicion»), ampliable por mods.
- Linterna con batería, cuerda, palanca y máscara de gas con durabilidad/consumo y recarga pagada.
- Trampas detectables/desarmables con tirada de mecánica, ruido, daño y efectos de exposición;
  mecanismos con opciones, solución, bloqueo de pasos y consumo de herramientas.
- Estados de exposición con protección, daño diferido y avance por tiempo; ganchos para el motor
  de expedición (al_entrar_sala, al_registrar_sala, bloquear_paso, opciones_sala, al_pasar_horas).
"""
import random

from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_trampas", {
    "gasto_luz_turno": 10,
    "dano_trampa": 14,
    "dano_exposicion": 10,
    "ruido_desarme_fallo": 25,
    "ruido_palanca": 20,
    "coste_recarga": 35,
    "luz_aviso_pct": 20,
    "retardo_efecto_min": 15,
}, {
    "frases_luz_baja": ["La batería de la linterna baja al {pct}%."],
    "frases_trampa_ok": ["Detectas y desarmas la trampa «{nombre}» sin hacer ruido."],
    "frases_trampa_mal": ["La trampa «{nombre}» se activa: sufres daño y aumenta el ruido en la galería."],
    "frases_trampa_detectada": ["Detectas la trampa «{nombre}»: {pista}"],
    "frases_trampa_oculta": ["No detectas nada raro en «{nombre}»."],
    "frases_sin_palanca": ["No te queda palanca útil para desarmar «{nombre}»."],
    "frases_sin_cuerda": ["No te queda cuerda utilizable."],
    "frases_cuerda_ok": ["Usas un tramo de cuerda. Quedan {n} usos."],
    "frases_mecanismo_ok": ["Resuelves el mecanismo «{nombre}» ({tipo}) y se abre el paso."],
    "frases_mecanismo_mal": ["La combinación del mecanismo «{nombre}» no encaja."],
    "frases_mecanismo_bloquea": ["El paso está cerrado por el mecanismo «{nombre}»."],
    "frases_exposicion": ["Exposición detectada: {estado}. Conviene equipar máscara o evacuar."],
    "frases_protegido": ["La máscara de gas filtra {estado}. Filtros restantes: {f}."],
    "frases_efecto_diferido": ["El efecto de {estado} empeora: pierdes {dano} de salud."],
    "frases_equipo_ok": ["Recargas y revisas tu equipo de exploración por {euros}."],
    "frases_sin_dinero": ["No tienes {euros} para recargar el equipo."],
    "frases_estado_equipo": ["Linterna {l}%, cuerda {c}, palanca {p}, máscara {m} filtros; ruido {r}."],
    "frases_exposicion_actual": ["Exposición actual: {estado}."],
    "frases_sin_exposicion": ["Sin exposición activa."],
    "tipos_mecanismo": ["palanca", "dial", "secuencia", "llave"],
    "estados_exposicion": ["gas_toxico", "hipoxia", "hipotermia", "infeccion", "alucinacion", "veneno"],
})

ESTADOS_EXPOSICION = ("gas_toxico", "hipoxia", "hipotermia", "infeccion", "alucinacion", "veneno")
TIPOS_MECANISMO = ("palanca", "dial", "secuencia", "llave")
TRAMPAS_SERIE = {
    "losa_pinchos": {"id": "losa_pinchos", "nombre": "Losa de pinchos", "tipo": "pinchos", "sala": "galeria",
                     "deteccion": 4, "desarme": 4, "dano": 14, "ruido": 25, "efectos": [],
                     "efecto_diferido_min": 0, "al_entrar": False, "al_registrar": False,
                     "pista": "El suelo suena hueco junto al arco."},
    "gas_pozo": {"id": "gas_pozo", "nombre": "Bolsas de gas en el pozo", "tipo": "gas", "sala": "pozo",
                 "deteccion": 5, "desarme": 5, "dano": 8, "ruido": 0, "efectos": ["gas_toxico"],
                 "efecto_diferido_min": 0, "al_entrar": True, "al_registrar": False,
                 "pista": "Huele a humedad y a azufre."},
    "dardo_camara": {"id": "dardo_camara", "nombre": "Dardo envenenado", "tipo": "veneno", "sala": "camara_central",
                     "deteccion": 6, "desarme": 6, "dano": 10, "ruido": 10, "efectos": ["veneno"],
                     "efecto_diferido_min": 15, "al_entrar": False, "al_registrar": False,
                     "pista": "Un orificio diminuto apunta a la puerta."},
    "red_vestibulo": {"id": "red_vestibulo", "nombre": "Red de contrapeso", "tipo": "red", "sala": "vestibulo",
                      "deteccion": 4, "desarme": 4, "dano": 5, "ruido": 15, "efectos": [],
                      "efecto_diferido_min": 0, "al_entrar": False, "al_registrar": False,
                      "pista": "Una cuerda tensa cruza el suelo."},
}
MECANISMOS_SERIE = {
    "puerta_galeria": {"id": "puerta_galeria", "nombre": "Puerta de contrapeso de la galería", "tipo": "dial",
                       "sala": "galeria", "pista": "Los números del dintel suman nueve.",
                       "opciones": ["3", "4", "5", "6"], "solucion": "5", "ruido_fallo": 20,
                       "bloquea_desde": "galeria", "bloquea_hasta": "camara_central", "consumible": ""},
    "compuerta_pozo": {"id": "compuerta_pozo", "nombre": "Compuerta del pozo", "tipo": "palanca",
                       "sala": "pozo", "pista": "La palanca marcada con una gota abre el fondo.",
                       "opciones": ["Girar a la izquierda", "Tirar de la palanca"], "solucion": "Tirar de la palanca",
                       "ruido_fallo": 20, "bloquea_desde": "", "bloquea_hasta": "", "consumible": "palanca"},
}
EQUIPOS_SERIE = {
    "linterna": {"id": "linterna", "nombre": "Linterna de explorador", "tipo": "luz", "usos": 100, "protege": [],
                 "ayuda": "Ilumina la galería y gasta batería en cada sala."},
    "cuerda": {"id": "cuerda", "nombre": "Cuerda de escalada", "tipo": "cuerda", "usos": 3, "protege": [],
               "ayuda": "Permite cruzar pozos y salientes."},
    "palanca": {"id": "palanca", "nombre": "Palanca corta", "tipo": "palanca", "usos": 5, "protege": [],
                "ayuda": "Ayuda a desarmar trampas y fuerza mecanismos."},
    "mascara_gas": {"id": "mascara_gas", "nombre": "Máscara de gas", "tipo": "mascara", "usos": 3,
                    "protege": ["gas_toxico", "hipoxia"], "ayuda": "Filtra gases y humo mientras queden filtros."},
}
_TRAMPAS_MOD = {}
_MECANISMOS_MOD = {}
_EQUIPOS_MOD = {}


def _est(p):
    return p.j.expedicion_trampas


def configurar(d):
    """Carga catálogos declarativos de datos y mods (llamado en mundo.configurar_modulos)."""
    _TRAMPAS_MOD.clear()
    _MECANISMOS_MOD.clear()
    _EQUIPOS_MOD.clear()
    for t in (d.get("trampas") or []):
        if isinstance(t, dict) and t.get("id"):
            _TRAMPAS_MOD[str(t["id"])] = t
    for m in (d.get("mecanismos_expedicion") or []):
        if isinstance(m, dict) and m.get("id"):
            _MECANISMOS_MOD[str(m["id"])] = m
    for e in (d.get("equipos_expedicion") or []):
        if isinstance(e, dict) and e.get("id"):
            _EQUIPOS_MOD[str(e["id"])] = e


def trampas_disponibles():
    out = {k: dict(v) for k, v in TRAMPAS_SERIE.items()}
    out.update(_TRAMPAS_MOD)
    return out


def mecanismos_disponibles():
    out = {k: dict(v) for k, v in MECANISMOS_SERIE.items()}
    out.update(_MECANISMOS_MOD)
    return out


def equipos_disponibles():
    out = {k: dict(v) for k, v in EQUIPOS_SERIE.items()}
    out.update(_EQUIPOS_MOD)
    return out


def _tram_def(trampa_id):
    d = trampas_disponibles().get(str(trampa_id))
    if d:
        return d
    return {"id": str(trampa_id), "nombre": str(trampa_id), "tipo": "trampa", "sala": "",
            "deteccion": 5, "desarme": 5, "dano": AJ.entero("dano_trampa"),
            "ruido": AJ.entero("ruido_desarme_fallo"), "efectos": [], "efecto_diferido_min": 0,
            "al_entrar": False, "al_registrar": False, "pista": ""}


def _mec_def(mec_id):
    return mecanismos_disponibles().get(str(mec_id)) or {
        "id": str(mec_id), "nombre": str(mec_id), "tipo": "secuencia", "sala": "", "pista": "",
        "opciones": [], "solucion": "", "ruido_fallo": AJ.entero("ruido_palanca"),
        "bloquea_desde": "", "bloquea_hasta": "", "consumible": ""}


def _nivel(p, hab):
    fn = getattr(p, "nivel", None)
    if callable(fn):
        try:
            return int(fn(hab))
        except Exception:
            pass
    return 0


def _tirada(azar, a=1, b=10):
    az = azar if azar is not None else random
    try:
        return int(az.randint(a, b))
    except Exception:
        return (a + b) // 2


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


def consumir_luz(p):
    """Consume batería de linterna y devuelve si sigue iluminando."""
    est = _est(p)
    est.luz_bateria = max(0, int(est.luz_bateria) - AJ.entero("gasto_luz_turno"))
    if est.luz_bateria <= AJ.entero("luz_aviso_pct"):
        p.decir(tr(AJ.frase("frases_luz_baja", pct=est.luz_bateria)))
    return est.luz_bateria > 0


def usar_cuerda(p):
    """Gasta un uso de cuerda para cruzar pozos o salientes."""
    est = _est(p)
    if int(est.cuerda_usos) <= 0:
        p.decir(tr(AJ.frase("frases_sin_cuerda")))
        return False
    est.cuerda_usos = max(0, int(est.cuerda_usos) - 1)
    p.decir(tr(AJ.frase("frases_cuerda_ok", n=est.cuerda_usos)))
    return True


def detectar_trampa(p, trampa_id, azar=None):
    """Tira mecánica para descubrir una trampa antes de tocarla."""
    est = _est(p)
    t = _tram_def(trampa_id)
    nombre = tr(str(t.get("nombre", trampa_id)))
    if trampa_id in est.trampas_desarmadas or trampa_id in est.trampas_detectadas:
        return True
    ok = _tirada(azar) + _nivel(p, "mecanica") >= int(t.get("deteccion", 5))
    if ok:
        detectadas = list(est.trampas_detectadas)
        if trampa_id not in detectadas:
            detectadas.append(trampa_id)
        est.trampas_detectadas = detectadas
        p.decir(tr(AJ.frase("frases_trampa_detectada", nombre=nombre, pista=tr(str(t.get("pista") or "")))))
    else:
        p.decir(tr(AJ.frase("frases_trampa_oculta", nombre=nombre)))
    return ok


def _fallar_trampa(p, trampa_id, t=None):
    est = _est(p)
    t = t or _tram_def(trampa_id)
    nombre = tr(str(t.get("nombre", trampa_id)))
    est.ruido = min(100, int(est.ruido) + int(t.get("ruido", AJ.entero("ruido_desarme_fallo"))))
    dano = int(t.get("dano", AJ.entero("dano_trampa")))
    _danar(p, dano, f"trampa:{trampa_id}")
    for efecto in (t.get("efectos") or []):
        if str(efecto).strip():
            aplicar_exposicion(p, str(efecto), dano=max(1, dano // 2),
                               minutos=int(t.get("efecto_diferido_min", 0) or 0))
    p.decir(tr(AJ.frase("frases_trampa_mal", nombre=nombre)))


def desarmar_trampa(p, trampa_id, habilidad_ok=None, azar=None):
    """Intenta desarmar una trampa física con efecto en salud, ruido y durabilidad de palanca."""
    est = _est(p)
    if trampa_id in est.trampas_desarmadas:
        return True
    t = _tram_def(trampa_id)
    if int(est.palanca_dur) <= 0:
        p.decir(tr(AJ.frase("frases_sin_palanca", nombre=tr(str(t.get("nombre", trampa_id))))))
        return False
    if habilidad_ok is None:
        bono = _nivel(p, "mecanica") + (1 if int(est.palanca_dur) > 0 else 0)
        habilidad_ok = _tirada(azar) + bono >= int(t.get("desarme", 5))
    if habilidad_ok:
        desarmadas = list(est.trampas_desarmadas)
        if trampa_id not in desarmadas:
            desarmadas.append(trampa_id)
        est.trampas_desarmadas = desarmadas
        est.palanca_dur = max(0, int(est.palanca_dur) - 1)
        detectadas = list(est.trampas_detectadas)
        if trampa_id not in detectadas:
            detectadas.append(trampa_id)
        est.trampas_detectadas = detectadas
        p.decir(tr(AJ.frase("frases_trampa_ok", id=trampa_id, nombre=tr(str(t.get("nombre", trampa_id))))))
        return True
    _fallar_trampa(p, trampa_id, t)
    return False


def tipos_mecanismo_validos():
    """Tipos de mecanismo permitidos (de serie o ampliados por mods vía AJ)."""
    return set(AJ.lista("tipos_mecanismo")) if AJ.l.get("tipos_mecanismo") else set(TIPOS_MECANISMO)


def estados_exposicion_validos():
    """Estados de exposición permitidos (de serie o ampliados por mods vía AJ)."""
    return set(AJ.lista("estados_exposicion")) if AJ.l.get("estados_exposicion") else set(ESTADOS_EXPOSICION)


def bloquea_paso(p, origen, destino):
    """Devuelve True y avisa si un mecanismo sin resolver cierra el paso entre dos salas."""
    est = _est(p)
    for mec_id, m in mecanismos_disponibles().items():
        if mec_id in est.mecanismos_resueltos:
            continue
        a, b = str(m.get("bloquea_desde") or ""), str(m.get("bloquea_hasta") or "")
        if (a == origen and b == destino) or (a == destino and b == origen):
            p.decir(tr(AJ.frase("frases_mecanismo_bloquea", nombre=tr(str(m.get("nombre", mec_id))))))
            return True
    return False


def resolver_mecanismo(p, mec_id, tipo=None, acierto=None, intento=None):
    """Resuelve un mecanismo con opciones y solución; acepta acierto explícito para pruebas o mods."""
    m = _mec_def(mec_id)
    tipo = str(tipo or m.get("tipo") or "").strip()
    if not tipo:
        return False
    est = _est(p)
    nombre = tr(str(m.get("nombre", mec_id)))
    if acierto is None:
        if intento is None:
            acierto = True
        else:
            sol = m.get("solucion")
            acierto = (sol in (None, "")) or (str(intento) == str(sol))
    if acierto:
        res = list(est.mecanismos_resueltos)
        if mec_id not in res:
            res.append(mec_id)
        est.mecanismos_resueltos = res
        if m.get("consumible") == "palanca" and int(est.palanca_dur) > 0:
            est.palanca_dur = int(est.palanca_dur) - 1
        est.stats = dict(est.stats)
        est.stats["mecanismos"] = int(est.stats.get("mecanismos", 0)) + 1
        p.decir(tr(AJ.frase("frases_mecanismo_ok", id=mec_id, nombre=nombre, tipo=tr(tipo))))
        return True
    est.ruido = min(100, int(est.ruido) + int(m.get("ruido_fallo", AJ.entero("ruido_palanca"))))
    p.decir(tr(AJ.frase("frases_mecanismo_mal", id=mec_id, nombre=nombre)))
    return False


def aplicar_exposicion(p, estado="gas_toxico", dano=None, minutos=0):
    """Aplica un riesgo ambiental; la máscara protege frente a gas tóxico e hipoxia."""
    estado = str(estado or "").strip()
    if not estado:
        return False
    est = _est(p)
    if estado in ("gas_toxico", "hipoxia") and int(est.mascara_filtro) > 0:
        est.mascara_filtro = int(est.mascara_filtro) - 1
        est.stats = dict(est.stats)
        est.stats["filtros"] = int(est.stats.get("filtros", 0)) + 1
        p.decir(tr(AJ.frase("frases_protegido", estado=tr(estado), f=est.mascara_filtro)))
        return False
    cantidad = AJ.entero("dano_exposicion") if dano is None else int(dano)
    _danar(p, cantidad, f"exposicion:{estado}")
    est.exposicion = estado
    est.stats = dict(est.stats)
    est.stats["exposiciones"] = int(est.stats.get("exposiciones", 0)) + 1
    if int(minutos) > 0:
        pend = list(est.efectos_pendientes)
        pend.append({"estado": estado, "minutos": int(minutos), "dano": max(1, cantidad // 2)})
        est.efectos_pendientes = pend
    p.decir(tr(AJ.frase("frases_exposicion", estado=tr(estado))))
    return True


def al_pasar_horas(p, minutos):
    """Descuenta el reloj de los efectos diferidos de exposición (lo llama el motor de expedición)."""
    minutos = max(0, int(round(float(minutos or 0))))
    if not minutos:
        return []
    est = _est(p)
    pend = list(est.efectos_pendientes)
    quedan, aplicados = [], []
    for e in pend:
        if not isinstance(e, dict):
            continue
        restante = int(e.get("minutos", 0)) - minutos
        if restante > 0:
            e = dict(e)
            e["minutos"] = restante
            quedan.append(e)
            continue
        estado = str(e.get("estado") or "exposicion")
        dano = int(e.get("dano", 0) or 0)
        _danar(p, dano, f"exposicion_diferida:{estado}")
        p.decir(tr(AJ.frase("frases_efecto_diferido", estado=tr(estado), dano=dano)))
        aplicados.append(e)
    est.efectos_pendientes = quedan
    return aplicados


def recargar_equipo(p):
    """Restaura batería, cuerda, palanca y filtros de máscara; cobra el coste de recarga."""
    est = _est(p)
    coste = AJ.entero("coste_recarga")
    from .formato import euros
    if coste > 0 and hasattr(p, "pagar"):
        if not p.pagar(coste):
            p.decir(tr(AJ.frase("frases_sin_dinero", euros=euros(coste))))
            return False
    est.luz_bateria = 100
    est.cuerda_usos = 3
    est.palanca_dur = 5
    est.mascara_filtro = 3
    est.exposicion = ""
    est.efectos_pendientes = []
    est.ruido = 0
    est.stats = dict(est.stats)
    est.stats["recargas"] = int(est.stats.get("recargas", 0)) + 1
    p.decir(tr(AJ.frase("frases_equipo_ok", euros=euros(coste))))
    return True


def al_entrar_sala(p, sala_id, azar=None):
    """Gancho del motor: trampas ambientales de la sala al entrar."""
    det = _est(p)
    for tid, t in trampas_disponibles().items():
        if str(t.get("sala") or "") != str(sala_id):
            continue
        if not t.get("al_entrar") or tid in det.trampas_desarmadas:
            continue
        if tid not in det.trampas_detectadas:
            if detectar_trampa(p, tid, azar=azar):
                continue
        _fallar_trampa(p, tid, t)


def al_registrar_sala(p, sala_id, azar=None):
    """Gancho del motor: trampas que saltan al registrar una sala."""
    det = _est(p)
    for tid, t in trampas_disponibles().items():
        if str(t.get("sala") or "") != str(sala_id):
            continue
        if not t.get("al_registrar") or tid in det.trampas_desarmadas:
            continue
        if tid not in det.trampas_detectadas:
            if detectar_trampa(p, tid, azar=azar):
                continue
        _fallar_trampa(p, tid, t)


def menu_mecanismo(p, mec_id):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = _mec_def(mec_id)
    nombre = tr(str(m.get("nombre", mec_id)))
    opciones = []
    if m.get("pista"):
        opciones.append(Opcion(tr(str(m["pista"])), lambda: None, ayuda=tr("Pista del mecanismo.")))
    for op in (m.get("opciones") or []):
        texto = tr(str(op))
        opciones.append(Opcion(
            tr("Probar: {op}").format(op=texto),
            lambda op=op: resolver_mecanismo(p, mec_id, intento=op),
            ayuda=tr("Prueba esta posición del mecanismo; si falla hará ruido.")))
    opciones.append(Opcion(tr("Volver"), lambda: app.cerrar(m_actual[0]), ayuda=tr("Cierra el mecanismo.")))
    m_actual = [None]
    m_actual[0] = Menu(app, nombre, opciones)
    app.abrir(m_actual[0])
    return m_actual[0]


def opciones_sala(self, sala_id):
    """Opciones que el menú del motor de expedición añade dentro de una sala."""
    p = self.p
    if not self.si():
        return []
    res = []
    est = _est(p)
    for tid, t in trampas_disponibles().items():
        if str(t.get("sala") or "") != str(sala_id):
            continue
        if tid in est.trampas_desarmadas:
            continue
        nombre = tr(str(t.get("nombre", tid)))
        res.append(Opcion(
            tr("Desarmar trampa: {n}").format(n=nombre),
            lambda tid=tid: desarmar_trampa(p, tid),
            ayuda=tr("Trampa detectada o por detectar en esta sala; desarmarla consume una palanca y puede hacer ruido.")))
    for mid, mec in mecanismos_disponibles().items():
        if mid in est.mecanismos_resueltos:
            continue
        if str(mec.get("sala") or "") not in ("", str(sala_id)):
            continue
        nombre = tr(str(mec.get("nombre", mid)))
        res.append(Opcion(
            tr("Examinar mecanismo: {n}").format(n=nombre),
            lambda mid=mid: menu_mecanismo(p, mid),
            ayuda=tr("Abre un mecanismo de puzle con opciones y pista.")))
    return res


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


def menu_trampas_equipo(p):
    """Menú de estado y recarga del equipo de exploración."""
    est = _est(p)
    from .formato import euros
    opciones = [
        (tr(AJ.frase("frases_estado_equipo", l=est.luz_bateria, c=est.cuerda_usos, p=est.palanca_dur,
                     m=est.mascara_filtro, r=est.ruido)), lambda: None,
         tr("Resumen del equipo y del ruido que llevas acumulado.")),
        (tr(AJ.frase("frases_exposicion_actual", estado=tr(est.exposicion))) if est.exposicion
         else tr(AJ.frase("frases_sin_exposicion")), lambda: None,
         tr("Estado de exposición activo; la máscara filtra gases mientras queden filtros.")),
        (tr("Recargar y revisar equipo ({euros})").format(euros=euros(AJ.entero("coste_recarga"))),
         lambda: recargar_equipo(p),
         tr("Recarga batería, cuerda, palanca y filtros de máscara; cobra el coste indicado.")),
    ]
    return _abrir_menu_exp(p, tr("Equipo y mecanismos de exploración"), opciones)


@registrar
class ExpedicionTrampas(Subsistema):
    nombre = "expedicion_trampas"

    def si(self):
        try:
            activo = bool(self.p.cfg["expedicion_trampas"])
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "expedicion_trampas")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        lid = str(l.id).lower()
        if tipo not in ("cementerio", "ruinas", "museo", "descampado", "cripta", "monumento") \
                and lid not in ("cementerio", "museo"):
            return []
        return [Opcion(tr("Equipo y mecanismos de exploración"), lambda: menu_trampas_equipo(p),
                       ayuda=tr("Linterna, cuerda, palanca, máscara, trampas físicas y mecanismos de puzle."))]

    def al_entrar_sala(self, sala_id):
        al_entrar_sala(self.p, sala_id)

    def al_registrar_sala(self, sala_id):
        al_registrar_sala(self.p, sala_id)

    def al_pasar_horas(self, minutos):
        return al_pasar_horas(self.p, minutos)

    def bloquea_paso(self, origen, destino):
        return bloquea_paso(self.p, origen, destino)

    def bloquea_registro(self, sala_id):
        return False

    def opciones_sala(self, sala_id):
        return opciones_sala(self, sala_id)