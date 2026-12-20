"""Esquema del editor para equipo y logística de expedición (expedicion_equipo.py)."""
from juego.i18n import tr
from juego import expedicion_equipo
from .esquema_ganaderia import _campos, c

_NUM = {
    "salario_base": (tr("Salario base de reclutamiento"), tr("Euros"), 0, 2000),
    "carga_base_miembro": (tr("Capacidad base por miembro"), tr("Kilos"), 1, 100),
    "carga_extra_porteador": (tr("Capacidad extra de porteador"), tr("Kilos"), 0, 100),
    "moral_baja_umbral": (tr("Umbral de moral baja"), tr("Puntos"), 0, 100),
    "precio_racion": (tr("Precio por ración de campamento"), tr("Euros"), 0, 200),
    "carga_inicial": (tr("Capacidad de carga del protagonista"), tr("Kilos"), 0, 200),
    "moral_inicial": (tr("Moral inicial de cada miembro"), tr("Puntos"), 0, 100),
    "moral_max": (tr("Moral máxima"), tr("Puntos"), 1, 100),
    "parte_pct_defecto": (tr("Porcentaje de botín por defecto"), tr("Por ciento"), 0, 100),
    "reparto_tope_pct": (tr("Tope del reparto al equipo"), tr("Por ciento"), 0, 100),
    "sueldo_diario_pct": (tr("Sueldo diario sobre el coste de contratación"), tr("Por ciento"), 0, 100),
    "moral_sin_racion": (tr("Moral perdida al quedarse sin raciones"), tr("Puntos"), 0, 100),
    "moral_sin_sueldo": (tr("Moral perdida al no pagar la nómina"), tr("Puntos"), 0, 100),
}

_NUM_ROL = {
    "salario_pct": (tr("Porcentaje sobre el salario base"), tr("Por ciento"), 0, 500),
    "parte_pct": (tr("Parte del botín"), tr("Por ciento"), 0, 100),
    "carga_extra": (tr("Capacidad de carga extra"), tr("Kilos"), 0, 200),
    "bono_moral": (tr("Bono de moral"), tr("Puntos"), 0, 100),
    "bono_exploracion": (tr("Bono de exploración"), tr("Puntos"), 0, 100),
    "bono_combate": (tr("Bono de combate"), tr("Puntos"), 0, 100),
    "bono_mecanismos": (tr("Bono de mecanismos"), tr("Puntos"), 0, 100),
    "bono_medico": (tr("Bono médico"), tr("Puntos"), 0, 100),
    "bono_carga": (tr("Bono de carga"), tr("Puntos"), 0, 100),
    "bono_retirada": (tr("Bono de retirada"), tr("Puntos"), 0, 100),
}

_NUM_ORDEN = {
    "moral_dia": (tr("Cambio de moral al día"), tr("Puntos; puede ser negativo"), -20, 20),
    "bono_exploracion": (tr("Bono de exploración"), tr("Puntos"), 0, 100),
    "bono_combate": (tr("Bono de combate"), tr("Puntos"), 0, 100),
    "bono_mecanismos": (tr("Bono de mecanismos"), tr("Puntos"), 0, 100),
    "bono_carga": (tr("Bono de carga"), tr("Puntos"), 0, 100),
    "bono_retirada": (tr("Bono de retirada"), tr("Puntos"), 0, 100),
}

ESQUEMAS = {
    "ajuste_expedicion_equipo": {
        "titulo": tr("Equipo y logística de expedición"),
        "campos": _campos(expedicion_equipo.AJ, _NUM),
    },
    "rol_expedicion": {
        "titulo": tr("Rol del equipo de expedición"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
        ] + [c(k, e, "entero", a, minimo=lo, maximo=hi, defecto=0) for k, (e, a, lo, hi) in _NUM_ROL.items()],
    },
    "orden_expedicion": {
        "titulo": tr("Orden de campo del equipo"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
        ] + [c(k, e, "entero", a, minimo=lo, maximo=hi, defecto=0) for k, (e, a, lo, hi) in _NUM_ORDEN.items()],
    },
    "suministro_expedicion": {
        "titulo": tr("Suministro de expedición"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
            c("precio", tr("Precio"), "entero", tr("En euros."), minimo=0, maximo=10000, defecto=0),
            c("tipo", tr("Tipo de suministro"), req=True, ayuda=tr("racion, curacion o senal.")),
            c("efecto", tr("Efecto"), "entero", tr("Unidades o puntos según el tipo."), minimo=0, maximo=100, defecto=1),
        ],
    },
}

SECCIONES = [
    ("expedicion_equipo", tr("Equipo de expedición"), "ajuste_expedicion_equipo"),
    ("roles_expedicion", tr("Roles de expedición"), "rol_expedicion"),
    ("ordenes_expedicion", tr("Órdenes de campo"), "orden_expedicion"),
    ("suministros_expedicion", tr("Suministros de expedición"), "suministro_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES