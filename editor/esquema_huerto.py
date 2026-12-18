"""Esquema del editor para el huerto, los árboles frutales y el invernadero (huerto.py y evolucion.json)."""
from juego.i18n import tr
from juego import huerto


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_NUM = {
    "huerto_max_camas": (tr("Bancales del huerto con invernadero"), tr("Bancales bajo cubierta."), 1, 4),
    "huerto_invernadero_precio": (tr("Precio del invernadero"), tr("En euros."), 0, 100000),
    "huerto_max_arboles": (tr("Árboles frutales que caben"), tr("Plazas del huerto."), 1, 12),
    "huerto_riego_horas": (tr("Horas que cuesta regar el huerto"), "", 0.25, 12),
    "huerto_sembrar_horas": (tr("Horas que cuesta sembrar un bancal"), "", 0.25, 12),
    "huerto_cosechar_horas": (tr("Horas que cuesta cosechar el huerto"), "", 0.25, 12),
    "huerto_plantar_horas": (tr("Horas que cuesta plantar un árbol"), "", 0.25, 12),
    "huerto_agua_dia": (tr("Agua que gasta al día el huerto al aire libre"), tr("Puntos de agua."), 0, 100),
    "huerto_agua_invernadero": (tr("Agua que gasta al día bajo el invernadero"), tr("Puntos de agua."), 0, 100),
    "huerto_lluvia": (tr("Agua que repone la lluvia al huerto"), tr("Puntos de agua."), 0, 100),
    "huerto_agua_min": (tr("Agua mínima antes de dañar el cultivo"), tr("Puntos de agua."), 0, 100),
    "huerto_dano_seca": (tr("Daño a la salud por sequía"), tr("Puntos de salud al día."), 0, 100),
    "huerto_pasada_dias": (tr("Días de retraso antes de dañar la cosecha"), "", 0, 30),
    "huerto_dano_pasada": (tr("Daño a la salud por cosecha pasada"), tr("Puntos de salud al día."), 0, 100),
    "huerto_precio_var": (tr("Variación diaria del precio de venta"), tr("Por ciento."), 0, 100),
    "huerto_bancal_precio": (tr("Precio de un bancal extra"), tr("En euros."), 0, 100000),
    "huerto_bancales_max": (tr("Bancales extra que se pueden comprar"), "", 0, 10),
    "huerto_maquinaria_precio": (tr("Precio de la primera mejora de maquinaria"), tr("Cada nivel cuesta el precio por el nivel."), 0, 100000),
    "huerto_maquinaria_max": (tr("Nivel máximo de la maquinaria"), "", 0, 5),
    "huerto_maquinaria_agua": (tr("Agua que ahorra cada nivel de maquinaria"), tr("Por ciento."), 0, 100),
    "huerto_maquinaria_horas": (tr("Horas de cosecha que ahorra cada nivel de maquinaria"), tr("Por ciento."), 0, 100),
    "huerto_jornal_dia": (tr("Jornal diario del jornalero"), tr("En euros."), 0, 10000),
}
_FRASES = {
    "frases_sin_granja": (tr("Aviso de que hace falta una granja"), ""),
    "frases_compra_invernadero": (tr("Aviso de invernadero montado"), "{camas}"),
    "frases_ya_invernadero": (tr("Aviso de que ya hay invernadero"), ""),
    "frases_sembrar": (tr("Aviso de siembra en el huerto"), "{cultivo} y {dias}"),
    "frases_sembrar_inv": (tr("Aviso de siembra bajo invernadero"), "{cultivo} y {dias}"),
    "frases_fuera_estacion": (tr("Aviso de cultivo fuera de estación"), "{cultivo}"),
    "frases_camas_llenas": (tr("Aviso de que no quedan bancales libres"), ""),
    "frases_regar": (tr("Aviso de riego del huerto"), ""),
    "frases_nada_que_regar": (tr("Aviso de que no hay nada que regar"), ""),
    "frases_cosecha": (tr("Aviso de cosecha de los bancales"), "{detalle}"),
    "frases_nada_listo": (tr("Aviso de que no hay nada listo en el huerto"), ""),
    "frases_plantar_arbol": (tr("Aviso de árbol frutal plantado"), "{arbol} y {dias}"),
    "frases_arboles_llenos": (tr("Aviso de que no caben más árboles"), ""),
    "frases_cosecha_arboles": (tr("Aviso de cosecha de los árboles"), "{detalle}"),
    "frases_arboles_nada": (tr("Aviso de que ningún árbol tiene fruta"), ""),
    "frases_venta": (tr("Aviso de venta de la cosecha del huerto"), "{detalle} y {euros}"),
    "frases_sin_cosecha": (tr("Aviso de que no hay cosecha que vender"), ""),
    "frases_huerto_perdida": (tr("Aviso de bancal perdido por sequía"), ""),
    "frases_bancal": (tr("Aviso de bancal comprado"), "{n}"),
    "frases_bancal_tope": (tr("Aviso de que no caben más bancales"), ""),
    "frases_maquinaria": (tr("Aviso de mejora de maquinaria"), "{n} y {euros}"),
    "frases_maquinaria_tope": (tr("Aviso de maquinaria al máximo"), ""),
    "frases_jornalero": (tr("Aviso de jornalero contratado"), "{euros}"),
    "frases_jornalero_no": (tr("Aviso de jornalero despedido"), ""),
    "frases_jornal_impagado": (tr("Aviso de jornalero que se va sin cobrar"), ""),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in huerto.AJ._n.items():
        e, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and float(minimo).is_integer() and float(maximo).is_integer()
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo,
                        grupo=tr("Números"), defecto=int(serie) if entero else serie))
    for k in huerto.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. ") + ((tr("Huecos: ") + huecos + ". ") if huecos else "")
                        + tr("[o|a] cambia con tu protagonista."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_huerto": {"titulo": tr("Huerto, árboles frutales e invernadero: números y frases"), "campos": _campos()},
}
SECCIONES = [("huerto", tr("Huerto, árboles frutales e invernadero: números y frases"), "ajuste_huerto")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES