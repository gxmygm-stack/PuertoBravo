"""Esquema del editor para la herboristería (herbolaria.py, con sus datos en data/datos/evolucion.json):
los números y las frases del ajuste, las plantas medicinales y las recetas de preparados."""
from juego.i18n import tr
from juego import herbolaria
from .esquema_ganaderia import _campos, c, _HORAS, _PCT

_NUM_HERBOLARIA = {
    "secar_horas": (tr("Horas que lleva secar una tanda de hierba"), _HORAS, 0.25, 24),
    "precio_var": (tr("Lo que sube o baja cada día el precio de los preparados"), _PCT, 0, 100),
    "parcelas_max": (tr("Bancales del jardín medicinal"), tr("Cuántas plantas caben a la vez."), 1, 100),
    "secar_ratio": (tr("Kilos frescos por cada kilo de hierba seca"), tr("Con 2, dos kilos frescos dan uno seco."), 1, 10),
    "caduca_dias": (tr("Días que aguanta un preparado antes de caducar"), tr("Con 0 no caduca."), 0, 3650),
    "farmacia_extra_pct": (tr("Porcentaje extra que paga la farmacia por los preparados"), _PCT, 0, 300),
    "farmacia_horas": (tr("Horas que lleva vender los preparados a la farmacia"), _HORAS, 0, 24),
}

_PLANTA = [
    c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra en minúscula: manzanilla, tomillo...")),
    c("nombre", tr("Nombre"), req=True, ayuda=tr("Como sale en el menú: manzanilla, caléndula.")),
    c("siembra", tr("Estaciones para sembrar"), "textos", tr("Una por línea: primavera, verano, otoño, invierno.")),
    c("crece", tr("Estaciones en las que crece"), "textos", tr("Una por línea.")),
    c("dias", tr("Días que tarda en madurar"), "entero", tr("Días del juego (el año tiene 28)."), minimo=1, maximo=365, defecto=5, req=True),
    c("kg", tr("Kilos frescos por planta"), "decimal", "", minimo=0, maximo=10000, defecto=6, req=True),
    c("precio_kg", tr("Precio de referencia por kilo fresco"), "decimal", tr("En euros."), minimo=0, maximo=10000, defecto=3),
    c("semilla", tr("Precio de la semilla"), "entero", tr("En euros, por cada planta sembrada."), minimo=0, maximo=10000, defecto=6, req=True),
]

_RECETA = [
    c("id", tr("Identificador"), req=True),
    c("nombre", tr("Nombre"), req=True, ayuda=tr("Como se dice en el menú: Infusión de manzanilla.")),
    c("planta", tr("Planta seca que gasta"), req=True, ayuda=tr("Un identificador de las plantas medicinales.")),
    c("kg", tr("Kilos de hierba seca que gasta cada lote"), "decimal", "", minimo=0.1, maximo=10000, defecto=2, req=True),
    c("sale", tr("Unidades que salen de cada lote"), "entero", "", minimo=1, maximo=10000, defecto=3, req=True),
    c("una", tr("Una unidad, con su artículo"), req=True),
    c("unidades", tr("Las unidades, en plural y sin número"), req=True),
    c("coste", tr("Lo demás que cuesta cada lote"), "entero", tr("Envases, etiquetas, azúcar..."), minimo=0, maximo=10000, defecto=1),
    c("horas", tr("Horas que lleva cada lote"), "entero", "", minimo=1, maximo=24, defecto=2),
    c("precio", tr("Precio de cada unidad en la cooperativa"), "decimal", tr("En euros, con la variación del día."), minimo=0, maximo=10000, defecto=5),
]

ESQUEMAS = {
    "ajuste_herbolaria": {"titulo": tr("Herboristería: números y frases"), "campos": _campos(herbolaria.AJ, _NUM_HERBOLARIA)},
    "planta_medicinal": {"titulo": tr("Planta medicinal"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": _PLANTA},
    "receta_herbolaria": {"titulo": tr("Receta de herboristería"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": _RECETA},
}
SECCIONES = [("herbolaria", tr("Herboristería: números y frases"), "ajuste_herbolaria"),
             ("plantas_medicinales", tr("Herboristería: plantas medicinales"), "planta_medicinal"),
             ("recetas_herbolaria", tr("Herboristería: recetas de preparados"), "receta_herbolaria")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES