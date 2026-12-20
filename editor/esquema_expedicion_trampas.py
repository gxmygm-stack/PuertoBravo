"""Esquema del editor para trampas, mecanismos y equipo de exploración (expedicion_trampas.py)."""
from juego.i18n import tr
from juego import expedicion_trampas
from .esquema_ganaderia import _campos, c

_NUM = {
    "gasto_luz_turno": (tr("Consumo de batería por turno (%)"), tr("Porcentaje"), 1, 100),
    "dano_trampa": (tr("Daño al activar una trampa"), tr("Puntos"), 0, 100),
    "dano_exposicion": (tr("Daño por exposición ambiental"), tr("Puntos"), 0, 100),
    "ruido_desarme_fallo": (tr("Ruido al fallar un desarme"), tr("Puntos"), 0, 100),
    "ruido_palanca": (tr("Ruido al forzar un mecanismo"), tr("Puntos"), 0, 100),
    "coste_recarga": (tr("Coste de recargar el equipo"), tr("Euros"), 0, 100000),
    "luz_aviso_pct": (tr("Umbral de aviso de batería baja (%)"), tr("Porcentaje"), 0, 100),
    "retardo_efecto_min": (tr("Minutos por defecto de un efecto diferido"), tr("Minutos"), 0, 1440),
}

ESQUEMAS = {
    "ajuste_expedicion_trampas": {
        "titulo": tr("Trampas, mecanismos y equipo de exploración"),
        "campos": _campos(expedicion_trampas.AJ, _NUM),
    },
    "trampa_expedicion": {
        "titulo": tr("Trampa de expedición"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("tipo", tr("Tipo de trampa"), ayuda=tr("pinchos, gas, veneno, red... libre para mods.")),
            c("sala", tr("Sala donde está"), ayuda=tr("Identificador de sala del sitio; vacío para trampas genéricas.")),
            c("deteccion", tr("Dificultad de detección"), "entero", tr("Tirada de mecánica más 1d10."), minimo=1, maximo=30, defecto=5),
            c("desarme", tr("Dificultad de desarme"), "entero", tr("Tirada de mecánica más palanca."), minimo=1, maximo=30, defecto=5),
            c("dano", tr("Daño al activarse"), "entero", tr("Puntos de salud."), minimo=0, maximo=200, defecto=14),
            c("ruido", tr("Ruido al activarse"), "entero", tr("Sube el ruido de la partida."), minimo=0, maximo=100, defecto=20),
            c("efectos", tr("Estados de exposición que causa"), "textos", tr("Uno por línea: gas_toxico, hipoxia, veneno...")),
            c("efecto_diferido_min", tr("Minutos hasta el efecto diferido"), "entero", tr("0 para daño inmediato."), minimo=0, maximo=1440, defecto=0),
            c("al_entrar", tr("Salta al entrar en la sala"), "si_no"),
            c("al_registrar", tr("Salta al registrar la sala"), "si_no"),
            c("pista", tr("Pista al detectarla"), "largo"),
        ],
    },
    "mecanismo_expedicion": {
        "titulo": tr("Mecanismo de puzzle"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("tipo", tr("Tipo de mecanismo"), req=True, ayuda=tr("palanca, dial, secuencia o llave.")),
            c("sala", tr("Sala donde está"), ayuda=tr("Identificador de sala; vacío si se examina desde cualquier sala.")),
            c("pista", tr("Pista"), "largo"),
            c("opciones", tr("Opciones del mecanismo"), "textos", tr("Una por línea: cada intento posible.")),
            c("solucion", tr("Solución correcta"), req=True, ayuda=tr("Debe coincidir con una de las opciones o con un valor válido.")),
            c("ruido_fallo", tr("Ruido al fallar"), "entero", tr("Puntos de ruido."), minimo=0, maximo=100, defecto=20),
            c("bloquea_desde", tr("Sala bloqueada (origen)"), ayuda=tr("Extremo del paso que queda cerrado hasta resolverlo.")),
            c("bloquea_hasta", tr("Sala bloqueada (destino)"), ayuda=tr("Otro extremo del paso bloqueado.")),
            c("consumible", tr("Herramienta que consume"), ayuda=tr("palanca o vacío.")),
        ],
    },
    "equipo_expedicion": {
        "titulo": tr("Equipo de expedición"),
        "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("tipo", tr("Tipo de equipo"), req=True, ayuda=tr("luz, cuerda, palanca, mascara...")),
            c("usos", tr("Usos iniciales"), "entero", tr("Cargas, tramos o filtros al recargar."), minimo=0, maximo=1000, defecto=3),
            c("protege", tr("Exposiciones que protege"), "textos", tr("Una por línea: gas_toxico, hipoxia...")),
            c("ayuda", tr("Ayuda para el jugador"), "largo"),
        ],
    },
}

SECCIONES = [
    ("expedicion_trampas", tr("Trampas y equipo"), "ajuste_expedicion_trampas"),
    ("trampas", tr("Trampas de expedición"), "trampa_expedicion"),
    ("mecanismos_expedicion", tr("Mecanismos de puzzle"), "mecanismo_expedicion"),
    ("equipos_expedicion", tr("Equipo de expedición"), "equipo_expedicion"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "bosque"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES