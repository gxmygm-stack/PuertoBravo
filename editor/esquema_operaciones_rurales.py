"""Esquema del editor para las operaciones y emergencias del campo (operaciones_rurales.py; evolucion.json:
operaciones_rurales)."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


ESQUEMAS = {
    "operacion_rural": {"titulo": tr("Operación o emergencia rural"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: incendio_forestal, rescate_riada...")),
        c("nombre", tr("Nombre de la operación"), req=True, ayuda=tr("Como aparece en el menú de la cooperativa.")),
        c("tipo", tr("Tipo"), "texto", tr("emergencia, rescate u operativo.")),
        c("horas", tr("Horas que lleva"), "decimal", "", minimo=0, maximo=24, req=True, defecto=3),
        c("cada", tr("Días de espera"), "entero", "", minimo=1, maximo=365, req=True, defecto=7),
        c("exito_pct", tr("Probabilidad de salir bien (%)"), "decimal", "", minimo=1, maximo=100, req=True, defecto=60),
        c("premio", tr("Paga si sale bien"), "entero", "", minimo=0, maximo=100000, req=True, defecto=250),
        c("ciudadania", tr("Prestigio entre los vecinos"), "decimal", "", minimo=0, maximo=100, defecto=2),
        c("prestigio", tr("Prestigio en la cooperativa"), "entero", "", minimo=0, maximo=100, defecto=2),
        c("reputacion", tr("Fama en la calle"), "entero", "", minimo=-20, maximo=20, defecto=0),
        c("herida", tr("Salud que pierdes si sale mal"), "decimal", "", minimo=0, maximo=100, defecto=15),
        c("ayuda", tr("Explicación para F1"), "texto", "", req=True),
        c("exito", tr("Frase si sale bien"), "texto", "", req=True),
        c("fallo", tr("Frase si sale mal"), "texto", "", req=True),
    ]},
}
SECCIONES = [("operaciones_rurales", tr("Operaciones y emergencias del campo"), "operacion_rural")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "campo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES