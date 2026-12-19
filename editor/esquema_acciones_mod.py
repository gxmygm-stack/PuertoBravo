"""Esquema del editor para acciones declarativas de lugar (acciones_mod.py)."""
from juego.i18n import tr
from .esquema_ganaderia import c

ESQUEMAS = {
    "accion_mod": {
        "titulo": tr("Acción declarativa de lugar para mods"),
        "campos": [
            c("id", tr("Identificador"), "texto", tr("Identificador único de la acción.")),
            c("tipo_lugar", tr("Tipo de lugar"), "texto", tr("Tipo de lugar donde aparece (vacío = cualquiera).")),
            c("texto", tr("Texto del botón"), "texto", tr("Etiqueta visible en el menú.")),
            c("ayuda", tr("Ayuda"), "texto", tr("Descripción corta para lector de pantalla.")),
            c("condicion_marca", tr("Marca requerida"), "texto", tr("Solo aparece si esta marca está activa.")),
            c("coste_dinero", tr("Coste en euros"), "entero", tr("Coste opcional."), min=0, max=100000),
            c("efectos", tr("Efectos sobre atributos"), "texto", tr("Diccionario atributo -> delta numérico.")),
            c("marca_salida", tr("Marca que activa"), "texto", tr("Marca persistente al ejecutar.")),
            c("mensaje", tr("Mensaje al completar"), "texto", tr("Frase mostrada tras ejecutar.")),
        ],
    }
}
SECCIONES = [("acciones_mod", tr("Acciones declarativas"), "accion_mod")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
