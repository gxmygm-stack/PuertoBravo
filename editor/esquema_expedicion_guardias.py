"""Esquema del editor para guardianes y jefes de expedición (expedicion_guardias.py)."""
from juego.i18n import tr
from juego import expedicion_guardias
from .esquema_ganaderia import _campos, c

_NUM = {
    "vida_base_jefe": (tr("Vida base de un guardián o jefe"), tr("Puntos"), 10, 1000),
    "escala_profundidad": (tr("Vida extra por nivel de profundidad"), tr("Puntos"), 0, 500),
    "dano_ataque": (tr("Daño base por ataque"), tr("Puntos"), 1, 200),
    "bonus_debilidad": (tr("Daño extra al usar debilidad"), tr("Puntos"), 0, 200),
    "dano_retirada": (tr("Daño al retirarse de un encuentro"), tr("Puntos"), 0, 100),
    "mitigacion_debilidad_pct": (tr("Reducción del contraataque al explotar la debilidad (%)"), tr("Porcentaje"), 0, 100),
    "umbral_salud_retirada": (tr("Salud mínima para recomendar retirada"), tr("Puntos"), 0, 100),
    "bonus_fase_pct": (tr("Aumento de daño enemigo por fase de jefe (%)"), tr("Porcentaje"), 0, 100),
    "umbral_alerta": (tr("Ruido acumulado que alerta a los guardianes"), tr("Puntos"), 1, 200),
}

ESQUEMAS = {
    "ajuste_expedicion_guardias": {
        "titulo": tr("Guardianes y jefes subterráneos"),
        "campos": _campos(expedicion_guardias.AJ, _NUM),
    },
    "guardia_expedicion": {
        "titulo": tr("Perfil de guardián o jefe subterráneo"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("tipo", tr("Tipo de guardián"), ayuda=tr("patrulla, emboscada, enjambre, guardian o jefe.")),
            c("naturaleza", tr("Naturaleza"), ayuda=tr("humano, animal, enjambre, constructo o no_muerto.")),
            c("debilidades", tr("Debilidades"), "textos", tr("Una por línea: luz, fuego, sonido, agua, humo...")),
            c("vida_base", tr("Vida base"), "entero", tr("Vida con profundidad 1."), minimo=1, maximo=5000, defecto=60),
            c("escala_vida", tr("Vida extra por profundidad"), "entero", tr("Se suma por cada nivel."), minimo=0, maximo=1000, defecto=15),
            c("dano", tr("Daño de contraataque"), "entero", tr("Daño base que devuelve al ser atacado."), minimo=1, maximo=200, defecto=10),
            c("escala_dano", tr("Daño extra por profundidad"), "entero", tr("Se suma al contraataque por nivel."), minimo=0, maximo=100, defecto=2),
            c("fases", tr("Fases de jefe"), "entero", tr("1 sin fases; 2 o 3 para jefes con fases."), minimo=1, maximo=5, defecto=1),
            c("botin", tr("Botín al derrotarlo"), "textos", tr("Uno por línea: identificadores de botines_guardia.")),
            c("sala", tr("Sala donde vigila"), ayuda=tr("Vacío si solo aparece por encuentros o alertas.")),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
        ],
    },
    "botin_guardia": {
        "titulo": tr("Botín de guardián"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("prob", tr("Probabilidad de soltarlo (%)"), "entero", tr("0 a 100."), minimo=0, maximo=100, defecto=100),
            c("valor", tr("Valor de referencia"), "entero", tr("Euros orientativos."), minimo=0, maximo=100000, defecto=0),
        ],
    },
}

SECCIONES = [
    ("expedicion_guardias", tr("Guardianes subterráneos"), "ajuste_expedicion_guardias"),
    ("guardias_expedicion", tr("Perfiles de guardián"), "guardia_expedicion"),
    ("botines_guardia", tr("Botines de guardián"), "botin_guardia"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES