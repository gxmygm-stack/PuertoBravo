"""Trampas, mecanismos de puzle, equipo de exploración y estados de exposición subterránea.

- Modela linterna con batería, cuerda, palanca y máscara de gas con durabilidad/consumo.
- Gestiona trampas detectables/desarmables, mecanismos (palanca, dial, secuencia, llave) y
  riesgos ambientales (gas tóxico, falta de oxígeno, hipotermia, infección, alucinación).
- Incluye cálculo de ruido y luz para sigilo subterráneo. Genérico y sin referencias a obras.
"""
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
}, {
    "frases_luz_baja": ["La batería de la linterna baja al {pct}%."],
    "frases_trampa_ok": ["Detectas y desarmas la trampa «{id}» sin hacer ruido."],
    "frases_trampa_mal": ["La trampa «{id}» se activa: sufres daño y aumenta el ruido en la galería."],
    "frases_mecanismo_ok": ["Resuelves el mecanismo «{id}» ({tipo}) y se abre el paso."],
    "frases_mecanismo_mal": ["La combinación del mecanismo «{id}» no encaja."],
    "frases_exposicion": ["Exposición detectada: {estado}. Conviene equipar máscara o evacuar."],
    "frases_protegido": ["La máscara de gas filtra {estado}. Filtros restantes: {f}."],
    "frases_equipo_ok": ["Recargas y revisas tu equipo de exploración."],
    "tipos_mecanismo": list(("palanca", "dial", "secuencia", "llave")),
    "estados_exposicion": list(("gas_toxico", "hipoxia", "hipotermia", "infeccion", "alucinacion")),
})

ESTADOS_EXPOSICION = ("gas_toxico", "hipoxia", "hipotermia", "infeccion", "alucinacion")
TIPOS_MECANISMO = ("palanca", "dial", "secuencia", "llave")


def _est(p):
    return p.j.expedicion_trampas


def consumir_luz(p):
    """Consume batería de linterna y devuelve si sigue iluminando."""
    est = _est(p)
    est.luz_bateria = max(0, int(est.luz_bateria) - AJ.entero("gasto_luz_turno"))
    if est.luz_bateria <= 20:
        p.decir(tr(AJ.frase("frases_luz_baja", pct=est.luz_bateria)))
    return est.luz_bateria > 0


def desarmar_trampa(p, trampa_id, habilidad_ok=True):
    """Intenta desarmar una trampa física con efecto en salud, ruido y durabilidad de palanca."""
    est = _est(p)
    if int(est.palanca_dur) <= 0:
        habilidad_ok = False
    if habilidad_ok:
        desarmadas = list(est.trampas_desarmadas)
        if trampa_id not in desarmadas:
            desarmadas.append(trampa_id)
        est.trampas_desarmadas = desarmadas
        est.palanca_dur = max(0, int(est.palanca_dur) - 1)
        p.decir(tr(AJ.frase("frases_trampa_ok", id=trampa_id)))
        return True
    est.ruido = min(100, int(est.ruido) + AJ.entero("ruido_desarme_fallo"))
    p.j.salud = max(0, int(getattr(p.j, "salud", 100)) - AJ.entero("dano_trampa"))
    p.decir(tr(AJ.frase("frases_trampa_mal", id=trampa_id)))
    return False


def tipos_mecanismo_validos():
    """Tipos de mecanismo permitidos (de serie o ampliados por mods vía AJ)."""
    return set(AJ.lista("tipos_mecanismo")) if AJ.l.get("tipos_mecanismo") else set(TIPOS_MECANISMO)


def estados_exposicion_validos():
    """Estados de exposición permitidos (de serie o ampliados por mods vía AJ)."""
    return set(AJ.lista("estados_exposicion")) if AJ.l.get("estados_exposicion") else set(ESTADOS_EXPOSICION)


def resolver_mecanismo(p, mec_id, tipo="secuencia", acierto=True):
    """Resuelve cualquier mecanismo de serie o definido por el mod."""
    if not str(tipo or "").strip():
        return False
    est = _est(p)
    if acierto:
        res = list(est.mecanismos_resueltos)
        if mec_id not in res:
            res.append(mec_id)
        est.mecanismos_resueltos = res
        p.decir(tr(AJ.frase("frases_mecanismo_ok", id=mec_id, tipo=tr(tipo))))
        return True
    est.ruido = min(100, int(est.ruido) + AJ.entero("ruido_palanca"))
    p.decir(tr(AJ.frase("frases_mecanismo_mal", id=mec_id)))
    return False


def aplicar_exposicion(p, estado="gas_toxico"):
    """Aplica riesgo ambiental; la máscara protege frente a gas tóxico e hipoxia."""
    if not str(estado or "").strip():
        return False
    est = _est(p)
    if estado in ("gas_toxico", "hipoxia") and int(est.mascara_filtro) > 0:
        est.mascara_filtro = int(est.mascara_filtro) - 1
        p.decir(tr(AJ.frase("frases_protegido", estado=tr(estado), f=est.mascara_filtro)))
        return False
    est.exposicion = estado
    p.j.salud = max(0, int(getattr(p.j, "salud", 100)) - AJ.entero("dano_exposicion"))
    p.decir(tr(AJ.frase("frases_exposicion", estado=tr(estado))))
    return True


def recargar_equipo(p):
    """Restaura batería, cuerda, palanca y filtros de máscara."""
    est = _est(p)
    est.luz_bateria = 100
    est.cuerda_usos = 3
    est.palanca_dur = 5
    est.mascara_filtro = 3
    est.exposicion = ""
    est.ruido = 0
    p.decir(tr(AJ.frase("frases_equipo_ok")))
    return True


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
    """Menú accesible de equipo, trampas y mecanismos."""
    est = _est(p)
    return _abrir_menu_exp(p, tr("Equipo y mecanismos de exploración"), [
        (tr("Comprobar luz ({b}%) y ruido ({r})").format(b=est.luz_bateria, r=est.ruido),
         lambda: consumir_luz(p),
         tr("Gasta batería de la linterna y avisa si queda baja.")),
        (tr("Desarmar trampa de prueba"),
         lambda: desarmar_trampa(p, "trampa_pasillo", True),
         tr("Intenta desarmar una trampa con la palanca; si falla, hace ruido y puede dañar.")),
        (tr("Resolver mecanismo de secuencia"),
         lambda: resolver_mecanismo(p, "mecanismo_puerta", "secuencia", True),
         tr("Prueba un mecanismo de puzle y abre el paso si aciertas.")),
        (tr("Recargar y revisar equipo"),
         lambda: recargar_equipo(p),
         tr("Recarga batería y suministros del equipo de exploración.")),
    ])


@registrar
class ExpedicionTrampas(Subsistema):
    nombre = "expedicion_trampas"

    def si(self):
        return bool(self.p.cfg["expedicion_trampas"]) and contenido.permite(self.p, "expedicion_trampas")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        if tipo not in ("cementerio", "ruinas", "museo", "descampado"):
            return []
        return [Opcion(tr("Equipo y mecanismos de exploración"), lambda: menu_trampas_equipo(p),
                       ayuda=tr("Linterna, cuerda, palanca, máscara, trampas físicas y mecanismos de puzle."))]
