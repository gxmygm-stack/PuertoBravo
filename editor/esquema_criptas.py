"""Esquema del editor para las catacumbas y los hallazgos (criptas.py y evolucion.json)."""
from juego.i18n import tr
from juego import criptas


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_NUM = {
    "precio_joyas": (tr("Lo que paga el anticuario por el valor de la pieza"), tr("Multiplica el valor de las piezas al venderlas."), 0, 10),
    "precio_donacion": (tr("Reputación que da cada pieza donada"), tr("Se suma por pieza al donar al museo."), 0, 10),
    "dano_min": (tr("Daño mínimo de un derrumbe"), tr("Puntos de salud."), 0, 100),
    "dano_max": (tr("Daño máximo de un derrumbe"), tr("Puntos de salud."), 0, 100),
}
_FRASES = {
    "frases_sin_dinero": (tr("Aviso de que faltan euros para los útiles"), ""),
    "frases_hoy": (tr("Aviso de que ya se ha bajado hoy"), ""),
    "frases_hallazgo": (tr("Encontrar una pieza"), "{pieza} y {euros}"),
    "frases_vacio": (tr("Incursión sin nada"), ""),
    "frases_derrumbe": (tr("Derrumbe"), "{dano}"),
    "frases_venta": (tr("Vender las piezas"), "{n} y {euros}"),
    "frases_donacion": (tr("Donar las piezas"), "{n}"),
    "frases_sin_piezas": (tr("Aviso de que no hay piezas"), ""),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in criptas.AJ._n.items():
        e, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and float(minimo).is_integer() and float(maximo).is_integer()
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo,
                        grupo=tr("Números"), defecto=int(serie) if entero else serie))
    for k in criptas.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. ") + ((tr("Huecos: ") + huecos + ". ") if huecos else "")
                        + tr("[o|a] cambia con tu protagonista."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_criptas": {"titulo": tr("Catacumbas: números y frases"), "campos": _campos()},
    "sitio_cripta": {"titulo": tr("Sitio de catacumbas"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: capilla_vieja, panteon_noble...")),
        c("nombre", tr("Nombre del sitio"), req=True, ayuda=tr("Con artículo: la capilla vieja, las catacumbas del puerto.")),
        c("coste", tr("Lo que cuestan los útiles"), "entero", tr("En euros."), minimo=0, maximo=100000, req=True, defecto=25),
        c("horas", tr("Horas que tarda la incursión"), "decimal", "", minimo=0.25, maximo=24, req=True, defecto=2),
        c("riesgo_pct", tr("Probabilidad de derrumbe"), "entero", tr("Por ciento."), minimo=0, maximo=100, req=True, defecto=20),
        c("hallazgo_pct", tr("Probabilidad de encontrar una pieza"), "entero", tr("Por ciento."), minimo=0, maximo=100, req=True, defecto=55),
        c("valor_min", tr("Valor mínimo de una pieza"), "entero", tr("En euros."), minimo=0, maximo=100000, req=True, defecto=40),
        c("valor_max", tr("Valor máximo de una pieza"), "entero", tr("En euros."), minimo=0, maximo=100000, req=True, defecto=160),
        c("piezas", tr("Nombres de las piezas que pueden salir"), "textos", tr("Una por línea."), req=True),
    ]},
}
SECCIONES = [("criptas", tr("Catacumbas: números y frases"), "ajuste_criptas"),
             ("sitios_cripta", tr("Catacumbas: sitios"), "sitio_cripta")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES