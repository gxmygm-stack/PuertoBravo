"""Esquema del editor para el ciclo de vida de reliquias (expedicion_reliquias.py)."""
from juego.i18n import tr
from juego import expedicion_reliquias
from .esquema_ganaderia import _campos, c

_NUM = {
    "precio_tasacion": (tr("Precio de tasar una reliquia"), tr("Euros"), 0, 500),
    "precio_restaurar": (tr("Precio de restaurar una reliquia"), tr("Euros"), 0, 1000),
    "coste_restaurar_extra": (tr("Suplemento de restauración para piezas no comunes"), tr("Euros"), 0, 2000),
    "valor_base_comun": (tr("Valor base de reliquia común"), tr("Euros"), 1, 5000),
    "valor_base_rara": (tr("Valor base de reliquia rara"), tr("Euros"), 1, 20000),
    "valor_base_unica": (tr("Valor base de reliquia única"), tr("Euros"), 1, 50000),
    "bonus_autentica_pct": (tr("Bonificación por autenticidad (%)"), tr("Porcentaje"), 0, 200),
    "penalizacion_replica_pct": (tr("Valor de una réplica (% del estimado)"), tr("Porcentaje"), 1, 100),
    "penalizacion_contaminacion_pct": (tr("Penalización por punto de contaminación (%)"), tr("Porcentaje"), 0, 50),
    "contaminacion_tope_pct": (tr("Tope máximo de penalización por contaminación (%)"), tr("Porcentaje"), 0, 90),
    "bonus_conjunto_pct": (tr("Bonificación por conjunto completo (%)"), tr("Porcentaje"), 0, 200),
    "integridad_restauracion": (tr("Integridad recuperada por restauración"), tr("Puntos"), 1, 100),
    "max_restauraciones": (tr("Restauraciones máximas por pieza"), tr("Veces"), 0, 10),
    "prestigio_donacion": (tr("Prestigio al donar una pieza legal"), tr("Puntos"), 0, 50),
    "prestigio_donacion_ilegal": (tr("Prestigio al donar una pieza sin procedencia legal"), tr("Puntos"), 0, 50),
    "prestigio_conjunto": (tr("Prestigio por completar un conjunto"), tr("Puntos"), 0, 50),
    "calor_venta_ilegal": (tr("Búsqueda policial por venta irregular"), tr("Puntos"), 0, 100),
    "calor_investigacion": (tr("Búsqueda policial al abrirse una investigación"), tr("Puntos"), 0, 100),
    "umbral_investigacion": (tr("Ventas irregulares antes de abrir investigación"), tr("Ventas"), 1, 20),
}

ESQUEMAS = {
    "ajuste_expedicion_reliquias": {
        "titulo": tr("Reliquias: tasación, restauración y circulación"),
        "campos": _campos(expedicion_reliquias.AJ, _NUM),
    },
    "reliquia_expedicion": {
        "titulo": tr("Reliquia del catálogo"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("categoria", tr("Categoría"), req=True, ayuda=tr("ceramica, numismatica, metal, orfebreria, documento...")),
            c("epoca", tr("Época"), ayuda=tr("antigua, clasica, colonial...")),
            c("rareza", tr("Rareza"), ayuda=tr("comun, rara o unica.")),
            c("integridad", tr("Integridad inicial"), "entero", tr("0 a 100."), minimo=0, maximo=100, defecto=60),
            c("fragilidad", tr("Fragilidad"), "entero", tr("0 a 100."), minimo=0, maximo=100, defecto=40),
            c("autentica", tr("Es auténtica"), "si_no", tr("La autenticidad solo se revela al tasar.")),
            c("contaminacion", tr("Contaminación inicial"), "entero", tr("Penaliza el valor hasta el tope."), minimo=0, maximo=100, defecto=0),
            c("conjunto", tr("Conjunto al que pertenece"), ayuda=tr("Vacío si no forma parte de un conjunto.")),
            c("valor_base", tr("Valor base"), "entero", tr("0 para usar el valor de serie según la rareza."), minimo=0, maximo=100000, defecto=0),
            c("legal", tr("Procedencia legal"), "si_no", tr("Solo las piezas legales entran en subasta.")),
            c("descripcion", tr("Descripción"), "largo"),
        ],
    },
    "canal_reliquia": {
        "titulo": tr("Canal de venta de reliquias"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("factor_pct", tr("Porcentaje del valor estimado"), "entero", tr("100 paga el valor tasado completo."), minimo=1, maximo=200, defecto=100),
            c("comision_pct", tr("Comisión (%)"), "entero", tr("Se descuenta del precio bruto."), minimo=0, maximo=100, defecto=0),
            c("exige_legal", tr("Exige procedencia legal"), "si_no"),
            c("requiere_tasada", tr("Exige tasación previa"), "si_no"),
            c("requiere_autentica", tr("Exige autenticidad"), "si_no"),
            c("fuente", tr("Fuente de ingreso"), ayuda=tr("oficios, bajos_fondos o auto según la legalidad de la pieza.")),
            c("delito", tr("Búsqueda policial al vender"), "entero", tr("0 para canales legales."), minimo=0, maximo=100, defecto=0),
            c("investigacion", tr("Puntos de investigación"), "entero", tr("Acumular hasta el umbral abre una investigación."), minimo=0, maximo=10, defecto=0),
            c("prestigio", tr("Prestigio por venta legal"), "entero", tr("Solo se aplica si la pieza es legal."), minimo=0, maximo=50, defecto=0),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
        ],
    },
}

SECCIONES = [
    ("expedicion_reliquias", tr("Reliquias"), "ajuste_expedicion_reliquias"),
    ("reliquias", tr("Catálogo de reliquias"), "reliquia_expedicion"),
    ("canales_reliquia", tr("Canales de venta de reliquias"), "canal_reliquia"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES