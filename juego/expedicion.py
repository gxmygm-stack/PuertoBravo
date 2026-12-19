"""Motor genérico de exploración subterránea por nodos de salas y pisos.

- Modela sitios persistentes (ruinas, cavernas, criptas o cámaras subterráneas) compuestos por
  salas con conexiones, pisos/profundidad, estados persistentes (sin explorar, registrada,
  saqueada, derrumbada), atajos desbloqueables y extracción con límite de tiempo.
- Funciona sin conexión y en línea como instancia privada por jugador bajo la capacidad «delitos»,
  liquidando el beneficio ilegal con la fuente auditada «bajos_fondos».
- Sin referencias narrativas fijas: los datos de sitios y salas viven en evolucion.json y se editan
  con editor/esquema_expedicion.py.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion", {
    "turnos_base": 12,
    "horas_sala": 0.5,
    "horas_registro": 0.5,
    "calor_extraccion": 4,
    "valor_pieza_base": 65,
}, {
    "frases_entrar": ["Entras en {sitio} y llegas a {sala} (nivel {piso}). Turnos de exploración: {turnos}."],
    "frases_mover": ["Avanzas hacia {sala} (nivel {piso}). Turnos restantes: {turnos}."],
    "frases_sin_conexion": ["No puedes ir directamente a {destino} desde {sala}."],
    "frases_derrumbada": ["El paso hacia {sala} está derrumbado."],
    "frases_registrar": ["Registras {sala} y encuentras: {botin}."],
    "frases_vacia": ["Ya no queda nada útil en {sala}."],
    "frases_atajo": ["Desbloqueas un atajo de salida directa desde {sala}."],
    "frases_extraer": ["Sales a la superficie con {n} piezas y las liquidas por {euros}."],
    "frases_tiempo": ["Se agota el tiempo de exploración: debes evacuar hacia la salida."],
    "frases_reset": ["Reinicias la instancia de {sitio}: las salas vuelven a su estado inicial."],
    "tipos_lugar": list(("cementerio", "ruinas", "museo", "descampado")),
})

SITIOS_SERIE = {
    "camara_norte": {
        "nombre": "Cámara subterránea norte",
        "profundidad": 2,
        "entrada": "vestibulo",
        "salas": {
            "vestibulo": {"nombre": "Vestíbulo de piedra", "piso": 0, "conexiones": ["galeria", "pozo"], "salida": True, "botin": ["fragmento_ceramica"]},
            "galeria": {"nombre": "Galería abovedada", "piso": 1, "conexiones": ["vestibulo", "camara_central"], "salida": False, "botin": ["moneda_antigua"]},
            "pozo": {"nombre": "Pozo de ventilación", "piso": 1, "conexiones": ["vestibulo", "camara_central"], "salida": False, "atajo": True, "botin": []},
            "camara_central": {"nombre": "Cámara central", "piso": 2, "conexiones": ["galeria", "pozo"], "salida": False, "botin": ["vasija_tallada", "placa_bronce"]},
        },
    }
}

ESTADOS_SALA = ("nueva", "registrada", "saqueada", "derrumbada")


def _est(p):
    return p.j.expedicion


_SITIOS_MOD = {}
_TIPOS_LUGAR_DEF = ("cementerio", "ruinas", "museo", "descampado")


def registrar_sitios(lista):
    """Permite cargar o ampliar sitios desde evolucion.json o un mod externo."""
    for s in (lista or []):
        if isinstance(s, dict) and s.get("id") and isinstance(s.get("salas"), dict):
            _SITIOS_MOD[str(s["id"])] = s


def sitios_disponibles():
    """Combina los sitios de serie con los definidos por datos o mods."""
    merged = dict(SITIOS_SERIE)
    merged.update(_SITIOS_MOD)
    return merged


def _sitio_cfg(sitio_id):
    return sitios_disponibles().get(sitio_id)


def _progreso(est, sitio_id):
    prog = dict(est.progreso_sitios)
    if sitio_id not in prog:
        prog[sitio_id] = {"salas": {}, "atajos": [], "completado": False}
    est.progreso_sitios = prog
    return prog[sitio_id]


def estado_sala(p, sitio_id, sala_id):
    """Devuelve el estado persistente de una sala para el jugador."""
    est = _est(p)
    sp = _progreso(est, sitio_id)
    return sp.get("salas", {}).get(sala_id, "nueva")


def entrar_sitio(p, sitio_id="camara_norte"):
    """Inicia o retoma una instancia privada de exploración en un sitio."""
    cfg = _sitio_cfg(sitio_id)
    if cfg is None:
        return False
    est = _est(p)
    est.sitio_actual = sitio_id
    est.sala_actual = cfg["entrada"]
    est.turnos_restantes = AJ.entero("turnos_base")
    _progreso(est, sitio_id)
    sala = cfg["salas"][est.sala_actual]
    p.decir(tr(AJ.frase("frases_entrar", sitio=tr(cfg["nombre"]), sala=tr(sala["nombre"]),
                        piso=sala["piso"], turnos=est.turnos_restantes)))
    return True


def mover_a_sala(p, destino):
    """Se desplaza a una sala conectada si no está derrumbada y queda tiempo."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual:
        return False
    if int(est.turnos_restantes) <= 0:
        p.decir(tr(AJ.frase("frases_tiempo")))
        return False
    actual = cfg["salas"][est.sala_actual]
    if destino not in actual["conexiones"] or destino not in cfg["salas"]:
        p.decir(tr(AJ.frase("frases_sin_conexion", destino=destino, sala=tr(actual["nombre"]))))
        return False
    if estado_sala(p, est.sitio_actual, destino) == "derrumbada":
        p.decir(tr(AJ.frase("frases_derrumbada", sala=tr(cfg["salas"][destino]["nombre"]))))
        return False
    est.sala_actual = destino
    est.turnos_restantes = max(0, int(est.turnos_restantes) - 1)
    if hasattr(p, "avanzar_horas"):
        p.avanzar_horas(AJ("horas_sala"))
    sala = cfg["salas"][destino]
    p.decir(tr(AJ.frase("frases_mover", sala=tr(sala["nombre"]), piso=sala["piso"], turnos=est.turnos_restantes)))
    return True


def registrar_sala(p):
    """Registra la sala actual, recoge botín pendiente y marca estado persistente."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual:
        return []
    sala_id = est.sala_actual
    sala = cfg["salas"][sala_id]
    prog = dict(est.progreso_sitios)
    sp = dict(prog.get(est.sitio_actual, {"salas": {}, "atajos": [], "completado": False}))
    salas_est = dict(sp.get("salas", {}))
    actual_est = salas_est.get(sala_id, "nueva")
    if actual_est in ("saqueada", "derrumbada"):
        p.decir(tr(AJ.frase("frases_vacia", sala=tr(sala["nombre"]))))
        return []
    hallado = list(sala.get("botin", []))
    if sala.get("atajo") and sala_id not in sp.get("atajos", []):
        atajos = list(sp.get("atajos", []))
        atajos.append(sala_id)
        sp["atajos"] = atajos
        p.decir(tr(AJ.frase("frases_atajo", sala=tr(sala["nombre"]))))
    salas_est[sala_id] = "saqueada" if hallado else "registrada"
    sp["salas"] = salas_est
    prog[est.sitio_actual] = sp
    est.progreso_sitios = prog
    est.botin_pendiente = list(est.botin_pendiente) + hallado
    if hasattr(p, "avanzar_horas"):
        p.avanzar_horas(AJ("horas_registro"))
    if hallado:
        p.decir(tr(AJ.frase("frases_registrar", sala=tr(sala["nombre"]), botin=", ".join(hallado))))
    else:
        p.decir(tr(AJ.frase("frases_vacia", sala=tr(sala["nombre"]))))
    return hallado


def derrumbar_sala(p, sala_id):
    """Marca una sala como derrumbada en el progreso del jugador."""
    est = _est(p)
    if not est.sitio_actual:
        return False
    prog = dict(est.progreso_sitios)
    sp = dict(prog.get(est.sitio_actual, {"salas": {}, "atajos": [], "completado": False}))
    salas_est = dict(sp.get("salas", {}))
    salas_est[sala_id] = "derrumbada"
    sp["salas"] = salas_est
    prog[est.sitio_actual] = sp
    est.progreso_sitios = prog
    return True


def extraer_y_liquidar(p):
    """Sale del sitio y liquida las piezas pendientes con la fuente auditada «bajos_fondos»."""
    est = _est(p)
    piezas = list(est.botin_pendiente)
    n = len(piezas)
    total = n * AJ.entero("valor_pieza_base")
    est.botin_pendiente = []
    est.sitio_actual = ""
    est.sala_actual = ""
    est.turnos_restantes = 0
    if total > 0:
        if hasattr(p, "ingresar"):
            p.ingresar(total, tr("Liquidación de hallazgos subterráneos"), "bajos_fondos")
        else:
            p.j.dinero = int(getattr(p.j, "dinero", 0)) + total
        if hasattr(p.j, "calor"):
            p.j.calor = int(getattr(p.j, "calor", 0)) + AJ.entero("calor_extraccion")
        p.decir(tr(AJ.frase("frases_extraer", n=n, euros=f"{total} €")))
    return total


def reiniciar_sitio(p, sitio_id="camara_norte"):
    """Reinicia la instancia privada de un sitio para volver a explorarlo."""
    cfg = _sitio_cfg(sitio_id)
    if cfg is None:
        return False
    est = _est(p)
    prog = dict(est.progreso_sitios)
    prog[sitio_id] = {"salas": {}, "atajos": [], "completado": False}
    est.progreso_sitios = prog
    p.decir(tr(AJ.frase("frases_reset", sitio=tr(cfg["nombre"]))))
    return True


def menu_expedicion(p):
    """Menú accesible de exploración por nodos de salas y pisos."""
    while True:
        est = _est(p)
        if not est.sitio_actual:
            sitios = sitios_disponibles()
            ops = [Opcion(f"entrar:{sid}", tr("Entrar en {n}").format(n=tr(sc.get("nombre", sid))))
                   for sid, sc in sitios.items()]
            ops.extend([Opcion(f"reset:{sid}", tr("Reiniciar {n}").format(n=tr(sc.get("nombre", sid))))
                        for sid, sc in sitios.items()])
            ops.append(Opcion("0", tr("Volver")))
            el = p.elegir(Menu(tr("Exploración subterránea"), ops))
            if isinstance(el, str) and el.startswith("entrar:"):
                entrar_sitio(p, el[7:])
            elif isinstance(el, str) and el.startswith("reset:"):
                reiniciar_sitio(p, el[6:])
            else:
                break
        else:
            cfg = _sitio_cfg(est.sitio_actual)
            sala = cfg["salas"][est.sala_actual]
            ops = [Opcion(f"ir:{cid}", tr("Ir a {s}").format(s=tr(cfg["salas"][cid]["nombre"])))
                   for cid in sala["conexiones"]]
            ops.append(Opcion("reg", tr("Registrar sala actual")))
            ops.append(Opcion("salir", tr("Extraer y salir ({n} piezas)").format(n=len(est.botin_pendiente))))
            ops.append(Opcion("0", tr("Volver")))
            m = Menu(tr(sala["nombre"]), ops)
            el = p.elegir(m)
            if el == "reg":
                registrar_sala(p)
            elif el == "salir":
                extraer_y_liquidar(p)
            elif isinstance(el, str) and el.startswith("ir:"):
                mover_a_sala(p, el[3:])
            else:
                break


@registrar
class Expedicion(Subsistema):
    nombre = "expedicion"

    def activo(self, p):
        return bool(contenido.disponible(p, "expedicion")) and bool(getattr(p.cfg, "expedicion", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        tipos = set(AJ.lista("tipos_lugar")) if AJ.l.get("tipos_lugar") else set(_TIPOS_LUGAR_DEF)
        if tipo not in tipos:
            return []
        return [Opcion(tr("Exploración subterránea"), lambda: menu_expedicion(p),
                       ayuda=tr("Entra en cámaras subterráneas por salas y pisos, recoge piezas y extrae el botín."))]
