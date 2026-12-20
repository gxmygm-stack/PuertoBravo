"""Motor genérico de exploración subterránea por nodos de salas y pisos.

- Sitios persistentes (ruinas, cavernas, criptas o cámaras) con salas, conexiones, pisos,
  estados persistentes (nueva, registrada, saqueada, derrumbada), atajos y extracción con turnos.
- Funciona sin conexión y en línea como instancia privada por jugador bajo la capacidad «delitos»,
  liquidando el beneficio con la fuente auditada «bajos_fondos».
- Los sitios y salas viven en evolucion.json y se editan con editor/esquema_expedicion.py.
"""
from . import contenido
from .ajustes import Ajustes
from .formato import euros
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
    "tipos_lugar": ["cementerio", "ruinas", "museo", "descampado"],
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
_SITIOS_MOD = {}


def _est(p):
    return p.j.expedicion


def registrar_sitios(lista):
    """Carga o amplía sitios desde evolucion.json o un mod externo."""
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
    sp = _progreso(_est(p), sitio_id)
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
    p.decir(AJ.frase("frases_entrar", sitio=tr(cfg["nombre"]), sala=tr(sala["nombre"]),
                     piso=sala["piso"], turnos=est.turnos_restantes), True)
    return True


def mover_a_sala(p, destino):
    """Se desplaza a una sala conectada si no está derrumbada y queda tiempo."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual or destino not in cfg.get("salas", {}):
        return False
    if int(est.turnos_restantes) <= 0:
        p.decir(AJ.frase("frases_tiempo"), True)
        return False
    actual = cfg["salas"][est.sala_actual]
    if destino not in actual.get("conexiones", []):
        p.decir(AJ.frase("frases_sin_conexion", destino=destino, sala=tr(actual["nombre"])), True)
        return False
    if estado_sala(p, est.sitio_actual, destino) == "derrumbada":
        p.decir(AJ.frase("frases_derrumbada", sala=tr(cfg["salas"][destino]["nombre"])), True)
        return False
    est.sala_actual = destino
    est.turnos_restantes = max(0, int(est.turnos_restantes) - 1)
    p.pasar_horas(float(AJ("horas_sala")))
    sala = cfg["salas"][destino]
    p.decir(AJ.frase("frases_mover", sala=tr(sala["nombre"]), piso=sala["piso"], turnos=est.turnos_restantes), True)
    return True


def registrar_sala(p):
    """Registra la sala actual, recoge el botín pendiente y marca su estado persistente."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual:
        return []
    sala_id = est.sala_actual
    sala = cfg["salas"][sala_id]
    prog = dict(est.progreso_sitios)
    sp = dict(prog.get(est.sitio_actual, {"salas": {}, "atajos": [], "completado": False}))
    salas_est = dict(sp.get("salas", {}))
    if salas_est.get(sala_id, "nueva") in ("saqueada", "derrumbada"):
        p.decir(AJ.frase("frases_vacia", sala=tr(sala["nombre"])), True)
        return []
    hallado = list(sala.get("botin", []))
    if sala.get("atajo") and sala_id not in sp.get("atajos", []):
        sp["atajos"] = list(sp.get("atajos", [])) + [sala_id]
        p.decir(AJ.frase("frases_atajo", sala=tr(sala["nombre"])), True)
    salas_est[sala_id] = "saqueada" if hallado else "registrada"
    sp["salas"] = salas_est
    prog[est.sitio_actual] = sp
    est.progreso_sitios = prog
    est.botin_pendiente = list(est.botin_pendiente) + hallado
    p.pasar_horas(float(AJ("horas_registro")))
    if hallado:
        p.decir(AJ.frase("frases_registrar", sala=tr(sala["nombre"]), botin=", ".join(hallado)), True)
    else:
        p.decir(AJ.frase("frases_vacia", sala=tr(sala["nombre"])), True)
    return hallado


def derrumbar_sala(p, sala_id):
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
        contenido.ingreso(p, "bajos_fondos", total)
        p.dar_dinero(total)
        p.decir(AJ.frase("frases_extraer", n=n, euros=euros(total)), True)
    return total


def reiniciar_sitio(p, sitio_id="camara_norte"):
    cfg = _sitio_cfg(sitio_id)
    if cfg is None:
        return False
    est = _est(p)
    prog = dict(est.progreso_sitios)
    prog[sitio_id] = {"salas": {}, "atajos": [], "completado": False}
    est.progreso_sitios = prog
    p.decir(AJ.frase("frases_reset", sitio=tr(cfg["nombre"])), True)
    return True


def menu_expedicion(p):
    """Menú accesible de exploración por nodos de salas y pisos."""
    app = p.app
    est = _est(p)
    m = None

    def cerrar_y_abrir():
        if m is not None:
            app.cerrar(m)
        menu_expedicion(p)

    def accion(fn):
        def hacer():
            fn()
            if m is not None:
                app.cerrar(m)
            menu_expedicion(p)
        return hacer

    def ops():
        est2 = _est(p)
        if not est2.sitio_actual:
            res = []
            for sid, sc in sitios_disponibles().items():
                nom = tr(sc.get("nombre", sid))
                res.append(Opcion(tr("Entrar en {n}").format(n=nom), accion(lambda sid=sid: entrar_sitio(p, sid)),
                                  ayuda=tr("Empieza una expedición privada en este sitio con turnos limitados.")))
                res.append(Opcion(tr("Reiniciar {n}").format(n=nom), accion(lambda sid=sid: reiniciar_sitio(p, sid)),
                                  ayuda=tr("Vuelve a dejar el sitio como recién descubierto.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de exploración.")))
            return res
        cfg = _sitio_cfg(est2.sitio_actual)
        if cfg is None or est2.sala_actual not in cfg.get("salas", {}):
            return [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de exploración."))]
        sala = cfg["salas"][est2.sala_actual]
        res = [Opcion(tr("Turnos restantes: {n}").format(n=int(est2.turnos_restantes)), lambda: None,
                      ayuda=tr("Cada paso o registro consume turnos antes de tener que salir."))]
        for cid in sala.get("conexiones", []):
            if cid not in cfg["salas"]:
                continue
            nombre = tr(cfg["salas"][cid]["nombre"])
            res.append(Opcion(tr("Ir a {s}").format(s=nombre), accion(lambda cid=cid: mover_a_sala(p, cid)),
                              ayuda=tr("Avanza a una sala conectada y gasta un turno.")))
        res.append(Opcion(tr("Registrar sala actual"), accion(lambda: registrar_sala(p)),
                          ayuda=tr("Recoge el botín de esta sala y desbloquea atajos.")))
        res.append(Opcion(tr("Extraer y salir ({n} piezas)").format(n=len(est2.botin_pendiente)),
                          accion(lambda: extraer_y_liquidar(p)),
                          ayuda=tr("Sales a la superficie y vendes lo reunido.")))
        res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de exploración.")))
        return res

    m = Menu(app, tr("Exploración subterránea"), ops)
    app.abrir(m)
    return m


@registrar
class Expedicion(Subsistema):
    nombre = "expedicion"

    def conectar(self, eventos):
        pass

    def si(self):
        return bool(self.p.cfg["expedicion"]) and contenido.permite(self.p, "expedicion")

    # compatibilidad con quien consulte el método con la partida como argumento
    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        if not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        try:
            tipos = {str(x) for x in AJ("tipos_lugar")}
        except KeyError:
            tipos = {"cementerio", "ruinas", "museo", "descampado"}
        if tipo not in tipos:
            return []
        return [Opcion(tr("Exploración subterránea"), lambda: menu_expedicion(self.p),
                       ayuda=tr("Entra en cámaras subterráneas por salas y pisos, recoge piezas y extrae el botín."))]
