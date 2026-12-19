"""Derechos de agua, ahorro por goteo, sequía, helada, granizo y seguro agrario.

- Gestiona la concesión de agua de riego de la parcela, la instalación de riego por goteo, mallas
  antigranizo y protección térmica contra heladas.
- Modela los tres grandes desastres climáticos del campo: sequía, helada y granizo, con reducción
  de daños gracias a las medidas preventivas y reclamación auditada del seguro agrario.
- Opción «Agua y desastres agrarios»: sí o no. En servidor va con la vida diaria (contenido.py).
- Números y frases en evolucion.json (sección «agua_desastres») y esquema en editor/esquema_agua_desastres.py.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("agua_desastres", {
    "precio_derecho_agua": 180,
    "extra_agua": 50,
    "precio_goteo": 240,
    "precio_malla_granizo": 220,
    "precio_helada": 160,
    "precio_seguro": 120,
    "indemnizacion_base": 260,
    "gasto_riego_normal": 25,
    "gasto_riego_goteo": 12,
}, {
    "frases_derecho": ["Amplías tu concesión de agua en {n} m³ por {euros}."],
    "frases_riego": ["Riegas tus parcelas gastando {n} m³. Quedan {q} m³ disponibles."],
    "frases_sin_agua": ["No te queda agua de riego suficiente. Amplía tu derecho o espera a las lluvias."],
    "frases_goteo": ["Instalas riego por goteo: ahorras más de la mitad del agua en cada riego."],
    "frases_malla": ["Colocas mallas antigranizo sobre la finca para proteger la cosecha."],
    "frases_helada": ["Instalas sistemas de protección contra heladas."],
    "frases_seguro": ["Contratas el seguro agrario de temporada por {euros}."],
    "frases_desastre": ["Alerta meteorológica: {tipo} en la comarca. Daño estimado en la cosecha: {pct}%."],
    "frases_indemnizacion": ["El seguro agrario te indemniza por {tipo} con {euros}."],
    "frases_sin_reclamo": ["No hay ningún desastre asegurado pendiente de indemnización."],
})

DESASTRES = {
    "sequia": ("sequía", 35),
    "helada": ("helada", 40),
    "granizo": ("granizo", 50),
}


def _est(p):
    return p.j.agua_desastres


def ampliar_derecho_agua(p):
    """Compra concesión legal adicional de agua de riego."""
    coste = AJ.entero("precio_derecho_agua")
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est = _est(p)
    extra = AJ.entero("extra_agua")
    est.derecho_agua = int(est.derecho_agua) + extra
    est.agua_disponible = int(est.agua_disponible) + extra
    p.decir(tr(AJ.frase("frases_derecho", n=extra, euros=f"{coste} €")))
    return True


def regar(p):
    """Consume agua de riego aplicando el ahorro del riego por goteo."""
    est = _est(p)
    gasto = AJ.entero("gasto_riego_goteo") if est.goteo else AJ.entero("gasto_riego_normal")
    if int(est.agua_disponible) < gasto:
        p.decir(tr(AJ.frase("frases_sin_agua")))
        return False
    est.agua_disponible = int(est.agua_disponible) - gasto
    p.decir(tr(AJ.frase("frases_riego", n=gasto, q=int(est.agua_disponible))))
    return True


def instalar_goteo(p):
    """Instala riego por goteo eficiente."""
    est = _est(p)
    coste = AJ.entero("precio_goteo")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.goteo or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.goteo = True
    p.decir(tr(AJ.frase("frases_goteo")))
    return True


def instalar_malla_granizo(p):
    """Instala mallas antigranizo."""
    est = _est(p)
    coste = AJ.entero("precio_malla_granizo")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.malla_granizo or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.malla_granizo = True
    p.decir(tr(AJ.frase("frases_malla")))
    return True


def instalar_proteccion_helada(p):
    """Instala protección antiheladas."""
    est = _est(p)
    coste = AJ.entero("precio_helada")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.proteccion_helada or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.proteccion_helada = True
    p.decir(tr(AJ.frase("frases_helada")))
    return True


def contratar_seguro(p):
    """Contrata seguro agrario frente a sequía, helada y granizo."""
    est = _est(p)
    coste = AJ.entero("precio_seguro")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.seguro_activo or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.seguro_activo = True
    p.decir(tr(AJ.frase("frases_seguro", euros=f"{coste} €")))
    return True


def aplicar_desastre(p, tipo="sequia"):
    """Aplica sequía, helada o granizo con mitigación por infraestructura."""
    if tipo not in DESASTRES:
        return False
    nombre, dano = DESASTRES[tipo]
    est = _est(p)
    if tipo == "sequia" and est.goteo:
        dano = max(5, dano // 2)
    elif tipo == "helada" and est.proteccion_helada:
        dano = max(5, dano // 2)
    elif tipo == "granizo" and est.malla_granizo:
        dano = max(5, dano // 3)
    est.desastre_activo = tipo
    est.perdida_pct = dano
    p.decir(tr(AJ.frase("frases_desastre", tipo=tr(nombre), pct=dano)))
    return dano


def reclamar_seguro(p):
    """Cobra indemnización auditada si había desastre y seguro contratado."""
    est = _est(p)
    if not est.desastre_activo or not est.seguro_activo:
        p.decir(tr(AJ.frase("frases_sin_reclamo")))
        return 0
    tipo = est.desastre_activo
    pago = int(round(AJ("indemnizacion_base") * (int(est.perdida_pct) / 40.0)))
    est.desastre_activo = ""
    est.perdida_pct = 0
    if hasattr(p, "ingresar"):
        p.ingresar(pago, tr("Indemnización de seguro agrario"), "agua_desastres")
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + pago
    p.decir(tr(AJ.frase("frases_indemnizacion", tipo=tr(DESASTRES[tipo][0]), euros=f"{pago} €")))
    return pago


def menu_agua_desastres(p):
    """Menú accesible de derechos de agua y prevención de desastres."""
    while True:
        est = _est(p)
        m = Menu(tr("Agua de riego y desastres agrarios"), [
            Opcion("1", tr("Regar parcelas ({a}/{t} m³)").format(a=int(est.agua_disponible), t=int(est.derecho_agua))),
            Opcion("2", tr("Ampliar derecho de agua")),
            Opcion("3", tr("Instalar riego por goteo")),
            Opcion("4", tr("Instalar mallas antigranizo")),
            Opcion("5", tr("Instalar protección contra heladas")),
            Opcion("6", tr("Contratar seguro agrario")),
            Opcion("7", tr("Reclamar indemnización del seguro")),
            Opcion("0", tr("Volver")),
        ])
        el = p.elegir(m)
        if el == "1":
            regar(p)
        elif el == "2":
            ampliar_derecho_agua(p)
        elif el == "3":
            instalar_goteo(p)
        elif el == "4":
            instalar_malla_granizo(p)
        elif el == "5":
            instalar_proteccion_helada(p)
        elif el == "6":
            contratar_seguro(p)
        elif el == "7":
            reclamar_seguro(p)
        else:
            break


@registrar
class AguaDesastres(Subsistema):
    nombre = "agua_desastres"

    def activo(self, p):
        return bool(contenido.disponible(p, "agua_desastres")) and bool(getattr(p.cfg, "agua_desastres", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None or not getattr(l, "id", None):
            return []
        try:
            from . import trabajos_mundo as TM
            if TM.campo_de(l) is None:
                return []
        except (ImportError, AttributeError):
            return []
        return [Opcion(tr("Agua de riego y desastres agrarios"), lambda: menu_agua_desastres(p),
                       ayuda=tr("Derechos de agua, goteo, mallas antigranizo, heladas y seguro agrario."))]
