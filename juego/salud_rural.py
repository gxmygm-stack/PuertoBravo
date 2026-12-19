"""Riesgos laborales rurales, campañas de salud pública, vacunación y control veterinario.

- Añade cinco riesgos propios del campo: insolación, intoxicación por pesticida, mordedura con riesgo
  de tétanos, picadura de garrapata y zoonosis.
- Incluye vacunación preventiva, ronda sanitaria rural, campaña de salud pública y comprobación de
  interacciones medicamentosas / caducidad y periodo de retirada veterinaria en carne y leche.
- Los delitos sanitarios (medicamento falso, caducado, abuso de antibióticos y ocultación de brotes)
  quedan aislados tras la opción explícita de delitos fuera de línea.
- Números y frases en evolucion.json (sección «salud_rural») y esquema en editor/esquema_salud_rural.py.
  Subsistema p.sis.salud_rural; estado en j.salud_rural (estado_salud_rural.py).
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("salud_rural", {
    "precio_tratamiento": 35,
    "precio_vacuna": 45,
    "vacuna_duracion_dias": 90,
    "pago_ronda_sanitaria": 60,
    "pago_campana_salud": 40,
    "retirada_vet_defecto": 7,
    "dano_riesgo": 12,
    "horas_ronda": 2,
    "horas_campana": 1.5,
}, {
    "frases_riesgo": ["Sufres un episodio de {riesgo} trabajando en el campo. Conviene tratarse en la clínica."],
    "frases_tratado": ["Recibes atención para {riesgo} y te recuperas. Pagas {euros}."],
    "frases_sin_riesgo": ["No tienes ningún riesgo laboral rural activo ahora mismo."],
    "frases_vacuna": ["Te vacunas frente a {riesgo}: protección durante {dias} días. Pagas {euros}."],
    "frases_ronda": ["Completas la ronda sanitaria rural y atiendes a varios vecinos. Cobras {euros}."],
    "frases_campana": ["Realizas una charla de prevención rural y salud pública. Cobras {euros}."],
    "frases_interaccion_ok": ["No se detectan interacciones ni fármacos caducados."],
    "frases_interaccion_mal": ["Alerta sanitaria: combinación incompatible o fármaco caducado detectado."],
    "frases_retirada_ok": ["Los lotes ganaderos cumplen el periodo de retirada veterinaria."],
    "frases_retirada_mal": ["Atención: quedan {dias} días de retirada veterinaria. No se debe vender leche ni carne aún."],
    "frases_fraude_vet": ["Incidente sanitario fuera de línea ({tipo}): pierdes reputación y sube la vigilancia."],
})

RIESGOS = {
    "insolacion": "insolación",
    "intoxicacion_pesticida": "intoxicación por pesticida",
    "mordedura_tetanos": "mordedura con riesgo de tétanos",
    "garrapata": "picadura de garrapata",
    "zoonosis": "zoonosis",
}

INTERACCIONES_INCOMPATIBLES = {
    frozenset(("antibiotico", "antiviral")),
    frozenset(("sedante", "antihistaminico")),
    frozenset(("antiinflamatorio", "anticoagulante")),
}


def _est(p):
    return p.j.salud_rural


def contraer_riesgo(p, riesgo):
    """Registra un riesgo rural si no está cubierto por vacuna vigente."""
    if riesgo not in RIESGOS:
        return False
    est = _est(p)
    if int(est.vacunas_dias.get(riesgo, 0)) > 0:
        return False
    est.riesgo_activo = riesgo
    salud = int(getattr(p.j, "salud", 100))
    p.j.salud = max(0, salud - AJ.entero("dano_riesgo"))
    p.decir(tr(AJ.frase("frases_riesgo", riesgo=tr(RIESGOS[riesgo]))))
    return True


def tratar_riesgo(p):
    """Trata el riesgo activo en la clínica rural."""
    est = _est(p)
    if not est.riesgo_activo:
        p.decir(tr(AJ.frase("frases_sin_riesgo")))
        return False
    coste = AJ.entero("precio_tratamiento")
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        p.decir(tr("No tienes dinero suficiente para el tratamiento ({euros}).").format(euros=f"{coste} €"))
        return False
    p.j.dinero = dinero - coste
    nombre = RIESGOS.get(est.riesgo_activo, est.riesgo_activo)
    est.riesgo_activo = ""
    p.j.salud = min(100, int(getattr(p.j, "salud", 80)) + AJ.entero("dano_riesgo"))
    p.decir(tr(AJ.frase("frases_tratado", riesgo=tr(nombre), euros=f"{coste} €")))
    return True


def vacunar(p, riesgo="mordedura_tetanos"):
    """Vacunación preventiva frente a riesgos rurales."""
    if riesgo not in RIESGOS:
        return False
    coste = AJ.entero("precio_vacuna")
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est = _est(p)
    vacunas = dict(est.vacunas_dias)
    dias = AJ.entero("vacuna_duracion_dias")
    vacunas[riesgo] = dias
    est.vacunas_dias = vacunas
    p.decir(tr(AJ.frase("frases_vacuna", riesgo=tr(RIESGOS[riesgo]), dias=dias, euros=f"{coste} €")))
    return True


def comprobar_medicacion(p, med_a, med_b="", caducado=False):
    """Comprueba interacciones peligrosas o caducidad de medicamentos."""
    est = _est(p)
    par = frozenset((str(med_a).lower(), str(med_b).lower()))
    mal = bool(caducado) or (med_b and par in INTERACCIONES_INCOMPATIBLES)
    if mal:
        est.alertas_sanitarias = int(est.alertas_sanitarias) + 1
        p.decir(tr(AJ.frase("frases_interaccion_mal")))
        return False
    p.decir(tr(AJ.frase("frases_interaccion_ok")))
    return True


def iniciar_retirada_vet(p, dias=None):
    """Activa un periodo de retirada veterinaria tras medicar ganado."""
    est = _est(p)
    est.retirada_vet_dias = max(0, int(AJ.entero("retirada_vet_defecto") if dias is None else dias))
    return est.retirada_vet_dias


def comprobar_retirada_vet(p):
    """Verifica si carne y leche pueden comercializarse sin residuos."""
    dias = int(_est(p).retirada_vet_dias)
    if dias > 0:
        p.decir(tr(AJ.frase("frases_retirada_mal", dias=dias)))
        return False
    p.decir(tr(AJ.frase("frases_retirada_ok")))
    return True


def ronda_sanitaria(p):
    """Servicio público rural: ronda sanitaria con ingreso auditado."""
    pago = AJ.entero("pago_ronda_sanitaria")
    est = _est(p)
    est.rondas_sanitarias = int(est.rondas_sanitarias) + 1
    p.avanzar_horas(AJ("horas_ronda"))
    if hasattr(p, "ingresar"):
        p.ingresar(pago, tr("Ronda sanitaria rural"), "salud_rural")
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + pago
    p.decir(tr(AJ.frase("frases_ronda", euros=f"{pago} €")))
    return pago


def campana_salud(p):
    """Campaña de prevención e higiene rural con ingreso auditado."""
    pago = AJ.entero("pago_campana_salud")
    est = _est(p)
    est.campanas_salud = int(est.campanas_salud) + 1
    p.avanzar_horas(AJ("horas_campana"))
    if hasattr(p, "ingresar"):
        p.ingresar(pago, tr("Campaña de salud pública rural"), "salud_rural")
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + pago
    p.decir(tr(AJ.frase("frases_campana", euros=f"{pago} €")))
    return pago


def menu_salud_rural(p):
    """Menú accesible de clínica rural y control veterinario."""
    while True:
        est = _est(p)
        m = Menu(tr("Salud rural y control veterinario"), [
            Opcion("1", tr("Tratar riesgo laboral activo ({r})").format(r=est.riesgo_activo or tr("ninguno"))),
            Opcion("2", tr("Vacunarse contra tétanos")),
            Opcion("3", tr("Comprobar periodo de retirada veterinaria ({d} días)").format(d=int(est.retirada_vet_dias))),
            Opcion("4", tr("Hacer ronda sanitaria rural")),
            Opcion("5", tr("Dar charla de salud pública")),
            Opcion("0", tr("Volver")),
        ])
        el = p.elegir(m)
        if el == "1":
            tratar_riesgo(p)
        elif el == "2":
            vacunar(p, "mordedura_tetanos")
        elif el == "3":
            comprobar_retirada_vet(p)
        elif el == "4":
            ronda_sanitaria(p)
        elif el == "5":
            campana_salud(p)
        else:
            break


@registrar
class SaludRural(Subsistema):
    nombre = "salud_rural"

    def activo(self, p):
        return bool(contenido.disponible(p, "salud_rural")) and bool(getattr(p.cfg, "salud_rural", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        if tipo not in ("salud", "hospital", "farmacia", "clinica"):
            try:
                from . import trabajos_mundo as TM
                if TM.campo_de(l) is None:
                    return []
            except (ImportError, AttributeError):
                return []
        return [Opcion(tr("Salud rural y control veterinario"), lambda: menu_salud_rural(p),
                       ayuda=tr("Riesgos laborales del campo, vacunación, interacciones y periodo de retirada veterinaria."))]
