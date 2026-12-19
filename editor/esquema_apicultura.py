"""Esquema del editor para la apicultura (apicultura.py; evolucion.json: apicultura y recetas_apicultura): los números,
las frases y las recetas de las colmenas, la miel y la cera."""
from juego.i18n import tr
from juego import apicultura


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_NUM = {
    "precio_colmena": (tr("Precio de montar una colmena"), tr("En euros."), 0, 1000000),
    "colmenas_max": (tr("Colmenas que caben en la granja"), "", 1, 1000),
    "miel_dia": (tr("Kilos de miel por colmena y día"), tr("En primavera y en verano."), 0, 100),
    "cera_dia": (tr("Kilos de cera por colmena y día"), "", 0, 100),
    "precio_kg_miel": (tr("Precio base del kilo de miel"), tr("En euros."), 0, 10000),
    "precio_kg_cera": (tr("Precio base del kilo de cera"), tr("En euros."), 0, 10000),
    "dias_cosecha": (tr("Días que hay que esperar entre cosechas"), "", 1, 365),
    "dias_max": (tr("Días que se acumulan como mucho sin cosechar"), "", 1, 365),
    "precio_var": (tr("Lo que sube o baja cada día el precio, por ciento"), "", 0, 100),
    "vender_horas": (tr("Horas que lleva vender lo de las colmenas"), "", 0, 24),
    "tratamiento_precio": (tr("Lo que cuesta tratar la varroa"), tr("En euros."), 0, 1000000),
    "tratar_horas": (tr("Horas que lleva el tratamiento"), "", 0, 24),
    "varroa_pct": (tr("Probabilidad diaria de que aparezca la varroa, por ciento"), "", 0, 100),
    "robo_pct": (tr("Probabilidad diaria de que roben una colmena, por ciento"), "", 0, 100),
    "bono_por_colmena": (tr("Polinización que da cada colmena sana, por ciento"), "", 0, 100),
    "bono_max": (tr("Polinización máxima, por ciento"), tr("Tope del bono que sube las cosechas del huerto y los frutales."), 0, 100),
}
_FRASES = {
    "frases_sin_colmenas": (tr("No hay colmenas"), ""),
    "frases_fuera_temporada": (tr("Fuera de temporada"), ""),
    "frases_espera": (tr("Faltan días para cosechar"), "{dias}"),
    "frases_cosecha": (tr("Cosechar miel y cera"), "{miel}, {cera} y {n}"),
    "frases_comprada": (tr("Montar una colmena"), "{n} y {euros}"),
    "frases_max": (tr("No caben más colmenas"), ""),
    "frases_varroa": (tr("Aviso de varroa"), ""),
    "frases_robo": (tr("Robo de una colmena"), "{n}"),
    "frases_sana": (tr("Las colmenas están sanas"), ""),
    "frases_tratada": (tr("Tratamiento de la varroa"), "{euros}"),
    "frases_sin_entrada": (tr("Falta miel o cera"), "{entrada}, {cantidad} y {hay}"),
    "frases_elaborar": (tr("Elaborar velas, jabón o dulces"), "{salida}, {cantidad} y {entrada}"),
    "frases_venta": (tr("Vender lo de las colmenas"), "{lista} y {euros}"),
    "frases_nada_vender": (tr("No hay nada que vender"), ""),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in apicultura.AJ._n.items():
        e, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and float(minimo).is_integer() and float(maximo).is_integer()
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo,
                        grupo=tr("Números"), defecto=int(serie) if entero else serie))
    for k in apicultura.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. ") + ((tr("Huecos: ") + huecos + ". ") if huecos else ""),
                        grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_apicultura": {"titulo": tr("La apicultura: números y frases"), "campos": _campos()},
    "receta_apicultura": {"titulo": tr("Receta de la apicultura"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: velas_cera, jabon_miel...")),
        c("nombre", tr("Nombre de lo que se elabora"), req=True, ayuda=tr("Con su artículo, como va en mitad de una frase.")),
        c("entrada", tr("De qué se hace"), req=True, ayuda=tr("miel, cera o el identificador de otra receta de la apicultura.")),
        c("kg", tr("Cantidad que gasta"), "decimal", tr("Kilos de miel o de cera, o unidades si es de otra receta."), minimo=0.01, maximo=10000, req=True, defecto=1),
        c("sale", tr("Unidades que salen"), "entero", "", minimo=1, maximo=10000, req=True, defecto=1),
        c("unidades", tr("Cómo se llaman las unidades"), req=True, ayuda=tr("En plural, como van en una lista: velas de cera.")),
        c("horas", tr("Horas que tarda"), "decimal", "", minimo=0, maximo=720, defecto=1),
        c("coste", tr("Coste en euros"), "entero", tr("Materiales y moldes; 0 si no cuesta dinero."), minimo=0, maximo=100000, defecto=0),
        c("precio", tr("Precio de venta por unidad"), "decimal", tr("En euros, antes de la variación diaria."), minimo=0, maximo=100000, req=True, defecto=2),
    ]},
}
SECCIONES = [("apicultura", tr("La apicultura: números y frases"), "ajuste_apicultura"),
             ("recetas_apicultura", tr("La apicultura: recetas"), "receta_apicultura")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES