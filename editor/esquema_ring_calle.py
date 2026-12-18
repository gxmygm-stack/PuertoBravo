"""Esquema del editor para las peleas clandestinas (ring_calle.py y evolucion.json)."""
from juego.i18n import tr
from juego import ring_calle


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_NUM = {
    "pistas_necesarias": (tr("Pistas necesarias para denunciar el ring"), "", 1, 50),
    "prob_investigar": (tr("Probabilidad de encontrar una pista"), tr("Por ciento."), 0, 100),
    "horas_investigar": (tr("Horas que tarda investigar"), "", 0.25, 24),
    "recompensa_denuncia": (tr("Recompensa por denunciar el ring"), tr("En euros."), 0, 1000000),
    "fama_denuncia": (tr("Reputación que da denunciar"), "", 0, 100),
    "sucio_bonus": (tr("Puntos extra de probabilidad por jugar sucio"), tr("Por ciento."), 0, 100),
    "sucio_premio": (tr("Porcentaje extra de premio por jugar sucio"), tr("Por ciento."), 0, 100),
    "sucio_dano": (tr("Daño extra si pierdes jugando sucio"), "", 0, 100),
}
_FRASES = {
    "frases_sin_salud": (tr("Aviso de poca salud"), "{n}"),
    "frases_hoy": (tr("Aviso de que ya se ha peleado hoy"), ""),
    "frases_ganar": (tr("Ganar la pelea limpia"), "{nombre} y {euros}"),
    "frases_ganar_sucio": (tr("Ganar la pelea con trampas"), "{nombre} y {euros}"),
    "frases_perder": (tr("Perder la pelea"), "{nombre} y {dano}"),
    "frases_investigado_hoy": (tr("Aviso de que ya se investigó hoy"), ""),
    "frases_sin_pista": (tr("Investigar sin suerte"), ""),
    "frases_pista": (tr("Encontrar una pista"), "{n} y {total}"),
    "frases_listo": (tr("Aviso de que hay pistas suficientes"), ""),
    "frases_sin_pistas_denunciar": (tr("Aviso de que faltan pistas"), "{total} y {n}"),
    "frases_denuncia": (tr("Denunciar el ring"), "{euros}"),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in ring_calle.AJ._n.items():
        e, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and float(minimo).is_integer() and float(maximo).is_integer()
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo,
                        grupo=tr("Números"), defecto=int(serie) if entero else serie))
    for k in ring_calle.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. ") + ((tr("Huecos: ") + huecos + ". ") if huecos else "")
                        + tr("[o|a] cambia con tu protagonista."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_ring_calle": {"titulo": tr("Ring clandestino: números y frases"), "campos": _campos()},
    "lucha_ring": {"titulo": tr("Lucha clandestina"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: callejera, jaula, campeonato...")),
        c("nombre", tr("Nombre de la pelea"), req=True, ayuda=tr("Con artículo: una pelea callejera, la jaula del almacén.")),
        c("coste", tr("Entrada"), "entero", tr("En euros."), minimo=0, maximo=1000000, req=True, defecto=10),
        c("premio", tr("Premio al ganar"), "entero", tr("En euros."), minimo=0, maximo=10000000, req=True, defecto=60),
        c("dificultad", tr("Dificultad del rival"), "entero", tr("De 0 a 100."), minimo=0, maximo=100, req=True, defecto=30),
        c("horas", tr("Horas que ocupa la pelea"), "decimal", "", minimo=0.25, maximo=24, req=True, defecto=1),
        c("salud_min", tr("Salud mínima para pelear"), "entero", tr("Puntos de salud."), minimo=1, maximo=100, req=True, defecto=25),
        c("sonido", tr("Cómo suena"), "ref", ref="sonido"),
    ]},
}
SECCIONES = [("ring_calle", tr("Ring clandestino: números y frases"), "ajuste_ring_calle"),
             ("luchas_ring", tr("Ring clandestino: peleas"), "lucha_ring")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES