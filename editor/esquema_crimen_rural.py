"""Esquema del editor para los delitos sucios del campo (crimen_rural.py; evolucion.json: crimen_rural)."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


ESQUEMAS = {
    "delito_rural": {"titulo": tr("Delito sucio del campo"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: pozo_ilegal, tala_ilegal...")),
        c("nombre", tr("Nombre del delito"), req=True, ayuda=tr("Como aparece en el menú de la cooperativa.")),
        c("horas", tr("Horas que lleva"), "decimal", "", minimo=0, maximo=24, req=True, defecto=2),
        c("cada", tr("Días de espera para repetirlo"), "entero", "", minimo=1, maximo=365, req=True, defecto=5),
        c("riesgo", tr("Riesgo de que te pillen (%)"), "decimal", "", minimo=0, maximo=100, req=True, defecto=25),
        c("botin_min", tr("Botín mínimo en negro"), "entero", "", minimo=0, maximo=100000, req=True, defecto=80),
        c("botin_max", tr("Botín máximo en negro"), "entero", "", minimo=0, maximo=100000, req=True, defecto=160),
        c("multa", tr("Multa si te pillan"), "entero", "", minimo=0, maximo=1000000, req=True, defecto=600),
        c("delito", tr("Puntos de búsqueda si te pillan"), "entero", "", minimo=0, maximo=10, req=True, defecto=3),
        c("gravedad", tr("Gravedad de los antecedentes (1-3)"), "entero", "", minimo=1, maximo=3, req=True, defecto=2),
        c("ayuda", tr("Explicación para F1"), "texto", "", req=True),
        c("hecho", tr("Frase si sale bien"), "texto", "", req=True),
        c("pillado", tr("Frase si te pillan"), "texto", "", req=True),
    ]},
}
SECCIONES = [("crimen_rural", tr("Delitos sucios del campo"), "delito_rural")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "sabotajes_campo"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES