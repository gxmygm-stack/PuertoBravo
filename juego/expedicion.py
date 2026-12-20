"""Motor genérico de exploración subterránea por nodos de salas y pisos.

- Sitios persistentes (ruinas, cavernas, criptas o cámaras) con salas, conexiones, pisos,
  estados persistentes (nueva, registrada, saqueada, derrumbada), atajos y extracción con turnos.
- Funciona sin conexión y en línea como instancia privada por jugador bajo la capacidad «delitos»,
  liquidando el beneficio con la fuente auditada «bajos_fondos» (o «oficios» si hay permiso legal).
- Los sitios, el catálogo de piezas y los ajustes viven en evolucion.json y se editan con
  editor/esquema_expedicion.py. Un mod puede añadir sitios y piezas con las mismas secciones.
"""
from . import contenido, museos, registro
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion", {
    "turnos_base": 12,
    "horas_sala": 0.5,
    "horas_registro": 0.5,
    "horas_salida": 0.5,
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
    "frases_extraer_vacio": ["Sales a la superficie con las manos vacías."],
    "frases_sin_salida": ["No puedes extraer aquí: vuelve a una sala con salida o desbloquea un atajo."],
    "frases_tiempo": ["Se agota el tiempo de exploración: debes evacuar hacia la salida."],
    "frases_reset": ["Reinicias la instancia de {sitio}: las salas vuelven a su estado inicial."],
    "tipos_lugar": ["cementerio", "ruinas", "museo", "descampado", "cripta"],
})

SITIOS_SERIE = {
    "camara_norte": {
        "id": "camara_norte",
        "nombre": "Cámara subterránea norte",
        "lugar": "cementerio",
        "profundidad": 2,
        "entrada": "vestibulo",
        "protegido": True,
        "salas": {
            "vestibulo": {"nombre": "Vestíbulo de piedra", "piso": 0, "conexiones": ["galeria", "pozo"], "salida": True,
                          "atajo": False, "botin": ["fragmento_ceramica"], "descripcion": "Una puerta de piedra da paso a un pasillo frío."},
            "galeria": {"nombre": "Galería abovedada", "piso": 1, "conexiones": ["vestibulo", "camara_central"], "salida": False,
                        "atajo": False, "botin": ["moneda_antigua"], "descripcion": "Los arcos de ladrillo se pierden en la oscuridad."},
            "pozo": {"nombre": "Pozo de ventilación", "piso": 1, "conexiones": ["vestibulo", "camara_central"], "salida": False,
                     "atajo": True, "botin": [], "descripcion": "Un pozo estrecho deja caer un hilo de aire fresco."},
            "camara_central": {"nombre": "Cámara central", "piso": 2, "conexiones": ["galeria", "pozo"], "salida": False,
                               "atajo": False, "botin": ["vasija_tallada", "placa_bronce"], "descripcion": "El techo se hunde sobre una cámara sellada."},
        },
    }
}

BOTIN_SERIE = {
    "fragmento_ceramica": {"id": "fragmento_ceramica", "nombre": "Fragmento de cerámica", "valor": 35},
    "moneda_antigua": {"id": "moneda_antigua", "nombre": "Moneda antigua", "valor": 90},
    "vasija_tallada": {"id": "vasija_tallada", "nombre": "Vasija tallada", "valor": 160},
    "placa_bronce": {"id": "placa_bronce", "nombre": "Placa de bronce", "valor": 210},
}

ESTADOS_SALA = ("nueva", "registrada", "saqueada", "derrumbada")
_SITIOS_MOD = {}
_BOTIN_MOD = {}


def _est(p):
    return p.j.expedicion


def _sub(p, nombre):
    return getattr(getattr(p, "sis", None), nombre, None)


def _normalizar_sala(sala_id, sala, sitio_id):
    if not isinstance(sala, dict):
        return None
    conexiones = [str(x) for x in (sala.get("conexiones") or []) if str(x).strip()]
    botin = [str(x) for x in (sala.get("botin") or []) if str(x).strip()]
    return {
        "id": str(sala.get("id") or sala_id),
        "nombre": str(sala.get("nombre") or sala_id),
        "piso": int(sala.get("piso", 0) or 0),
        "conexiones": conexiones,
        "salida": bool(sala.get("salida")),
        "atajo": bool(sala.get("atajo")),
        "botin": botin,
        "descripcion": str(sala.get("descripcion") or ""),
        "sitio": str(sitio_id),
    }


def _normalizar_sitio(sitio):
    if not isinstance(sitio, dict) or not sitio.get("id"):
        return None
    crudas = sitio.get("salas")
    salas = {}
    if isinstance(crudas, dict):
        for sid, sala in crudas.items():
            norm = _normalizar_sala(sid, sala, sitio["id"])
            if norm:
                salas[str(sid)] = norm
    elif isinstance(crudas, list):
        for sala in crudas:
            if isinstance(sala, dict) and sala.get("id"):
                norm = _normalizar_sala(sala["id"], sala, sitio["id"])
                if norm:
                    salas[str(sala["id"])] = norm
    if not salas:
        return None
    entrada = str(sitio.get("entrada") or next(iter(salas)))
    if entrada not in salas:
        entrada = next(iter(salas))
    return {
        "id": str(sitio["id"]),
        "nombre": str(sitio.get("nombre") or sitio["id"]),
        "lugar": str(sitio.get("lugar") or ""),
        "profundidad": max(1, int(sitio.get("profundidad", 1) or 1)),
        "entrada": entrada,
        "protegido": bool(sitio.get("protegido")),
        "salas": salas,
    }


def configurar_sitios(lista):
    """Sustituye los sitios y piezas cargados desde datos o mods (llamado al cargar la partida)."""
    _SITIOS_MOD.clear()
    for s in (lista or []):
        norm = _normalizar_sitio(s)
        if norm:
            _SITIOS_MOD[norm["id"]] = norm


def registrar_sitios(lista):
    """Carga o amplía sitios desde evolucion.json o un mod externo."""
    for s in (lista or []):
        norm = _normalizar_sitio(s)
        if norm:
            _SITIOS_MOD[norm["id"]] = norm


def configurar_botin(lista):
    _BOTIN_MOD.clear()
    for b in (lista or []):
        if isinstance(b, dict) and b.get("id"):
            _BOTIN_MOD[str(b["id"])] = b


def registrar_botin(lista):
    for b in (lista or []):
        if isinstance(b, dict) and b.get("id"):
            _BOTIN_MOD[str(b["id"])] = b


def sitios_disponibles():
    """Combina los sitios de serie con los definidos por datos o mods."""
    merged = {k: v for k, v in SITIOS_SERIE.items()}
    merged.update(_SITIOS_MOD)
    return merged


def botines_disponibles():
    merged = {k: v for k, v in BOTIN_SERIE.items()}
    merged.update(_BOTIN_MOD)
    return merged


def valor_botin(ident):
    b = botines_disponibles().get(str(ident))
    if b is not None:
        try:
            return max(0, int(round(float(b.get("valor", AJ("valor_pieza_base"))))))
        except (TypeError, ValueError):
            pass
    return AJ.entero("valor_pieza_base")


def nombre_botin(ident):
    b = botines_disponibles().get(str(ident))
    return tr(str(b.get("nombre"))) if b and b.get("nombre") else str(ident)


def _sitio_cfg(sitio_id):
    return sitios_disponibles().get(sitio_id)


def _progreso(est, sitio_id):
    prog = dict(est.progreso_sitios)
    if sitio_id not in prog or not isinstance(prog[sitio_id], dict):
        prog[sitio_id] = {"salas": {}, "atajos": [], "completado": False}
    sp = prog[sitio_id]
    sp.setdefault("salas", {})
    sp.setdefault("atajos", [])
    sp.setdefault("completado", False)
    est.progreso_sitios = prog
    return sp


def estado_sala(p, sitio_id, sala_id=None):
    est = _est(p)
    sid = sala_id if sala_id is not None else est.sala_actual
    sp = _progreso(est, sitio_id)
    return sp.get("salas", {}).get(sid, "nueva")


def esta_activo(p):
    cfg = getattr(p, "cfg", None)
    try:
        activo = bool(cfg["expedicion"])
    except (KeyError, TypeError):
        activo = True
    return activo and contenido.permite(p, "expedicion")


def entrar_sitio(p, sitio_id="camara_norte"):
    """Inicia o retoma una instancia privada de exploración en un sitio."""
    if not esta_activo(p):
        return False
    cfg = _sitio_cfg(sitio_id)
    if cfg is None:
        return False
    est = _est(p)
    est.sitio_actual = sitio_id
    est.sala_actual = cfg["entrada"]
    est.turnos_restantes = AJ.entero("turnos_base")
    sp = _progreso(est, sitio_id)
    sp["completado"] = False
    est.progreso_sitios = dict(est.progreso_sitios)
    est.stats = dict(est.stats)
    est.stats["entradas"] = int(est.stats.get("entradas", 0)) + 1
    sala = cfg["salas"][est.sala_actual]
    p.decir(tr(AJ.frase("frases_entrar", sitio=tr(cfg["nombre"]), sala=tr(sala["nombre"]),
                       piso=sala["piso"], turnos=est.turnos_restantes)), True)
    return True


def mover_a_sala(p, destino):
    """Se desplaza a una sala conectada si no está derrumbada y queda tiempo."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual or destino not in cfg.get("salas", {}):
        return False
    if int(est.turnos_restantes) <= 0:
        p.decir(tr(AJ.frase("frases_tiempo")), True)
        return False
    actual = cfg["salas"][est.sala_actual]
    if destino not in actual.get("conexiones", []):
        p.decir(tr(AJ.frase("frases_sin_conexion", destino=tr(cfg["salas"][destino]["nombre"]),
                           sala=tr(actual["nombre"]))), True)
        return False
    if estado_sala(p, est.sitio_actual, destino) == "derrumbada":
        p.decir(tr(AJ.frase("frases_derrumbada", sala=tr(cfg["salas"][destino]["nombre"]))), True)
        return False
    trampas = _sub(p, "expedicion_trampas")
    if trampas is not None and hasattr(trampas, "bloquea_paso") and trampas.bloquea_paso(est.sala_actual, destino):
        return False
    est.sala_actual = destino
    est.turnos_restantes = max(0, int(est.turnos_restantes) - 1)
    horas = float(AJ("horas_sala"))
    p.pasar_horas(horas)
    if trampas is not None and hasattr(trampas, "al_pasar_horas"):
        trampas.al_pasar_horas(int(round(horas * 60)))
    sala = cfg["salas"][destino]
    p.decir(tr(AJ.frase("frases_mover", sala=tr(sala["nombre"]), piso=sala["piso"],
                       turnos=est.turnos_restantes)), True)
    if trampas is not None and hasattr(trampas, "al_entrar_sala"):
        trampas.al_entrar_sala(destino)
    guardias = _sub(p, "expedicion_guardias")
    if guardias is not None and hasattr(guardias, "al_entrar_sala"):
        guardias.al_entrar_sala(destino)
    return True


def registrar_sala(p):
    """Registra la sala actual, recoge el botín pendiente y marca su estado persistente."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or not est.sala_actual:
        return []
    if int(est.turnos_restantes) <= 0:
        p.decir(tr(AJ.frase("frases_tiempo")), True)
        return []
    sala_id = est.sala_actual
    sala = cfg["salas"][sala_id]
    sp = _progreso(est, est.sitio_actual)
    salas_est = dict(sp.get("salas", {}))
    if salas_est.get(sala_id, "nueva") in ("saqueada", "derrumbada"):
        p.decir(tr(AJ.frase("frases_vacia", sala=tr(sala["nombre"]))), True)
        return []
    guardias = _sub(p, "expedicion_guardias")
    if guardias is not None and hasattr(guardias, "bloquea_registro") and guardias.bloquea_registro(sala_id):
        p.decir(tr("No puedes registrar la sala mientras haya un guardián en pie."), True)
        return []
    hallado = list(sala.get("botin", []))
    if sala.get("atajo") and sala_id not in sp.get("atajos", []):
        sp["atajos"] = list(sp.get("atajos", [])) + [sala_id]
        p.decir(tr(AJ.frase("frases_atajo", sala=tr(sala["nombre"]))), True)
    salas_est[sala_id] = "saqueada" if hallado else "registrada"
    sp["salas"] = salas_est
    est.progreso_sitios = dict(est.progreso_sitios)
    est.botin_pendiente = list(est.botin_pendiente) + hallado
    est.turnos_restantes = max(0, int(est.turnos_restantes) - 1)
    horas = float(AJ("horas_registro"))
    p.pasar_horas(horas)
    trampas = _sub(p, "expedicion_trampas")
    if trampas is not None and hasattr(trampas, "al_pasar_horas"):
        trampas.al_pasar_horas(int(round(horas * 60)))
    est.stats = dict(est.stats)
    est.stats["salas_registradas"] = int(est.stats.get("salas_registradas", 0)) + 1
    if hallado:
        nombres = ", ".join(nombre_botin(x) for x in hallado)
        p.decir(tr(AJ.frase("frases_registrar", sala=tr(sala["nombre"]), botin=nombres)), True)
    else:
        p.decir(tr(AJ.frase("frases_vacia", sala=tr(sala["nombre"]))), True)
    trampas = _sub(p, "expedicion_trampas")
    if trampas is not None and hasattr(trampas, "al_registrar_sala"):
        trampas.al_registrar_sala(sala_id)
    return hallado


def derrumbar_sala(p, sala_id):
    est = _est(p)
    if not est.sitio_actual:
        return False
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None or sala_id not in cfg.get("salas", {}):
        return False
    sp = _progreso(est, est.sitio_actual)
    salas_est = dict(sp.get("salas", {}))
    salas_est[sala_id] = "derrumbada"
    sp["salas"] = salas_est
    est.progreso_sitios = dict(est.progreso_sitios)
    return True


def _puede_salir(p, cfg, est):
    sala = cfg["salas"].get(est.sala_actual) or {}
    sp = _progreso(est, est.sitio_actual)
    return bool(sala.get("salida")) or est.sala_actual in sp.get("atajos", [])


def extraer_y_liquidar(p, forzar=False):
    """Sale del sitio y liquida las piezas pendientes con auditoría en línea."""
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None:
        return 0
    if not forzar and not _puede_salir(p, cfg, est):
        p.decir(tr(AJ.frase("frases_sin_salida")), True)
        return 0
    piezas = list(est.botin_pendiente)
    sitio_salida = est.sitio_actual
    convertidas = []
    reliquias = _sub(p, "expedicion_reliquias")
    if piezas and reliquias is not None and hasattr(reliquias, "al_extraer"):
        try:
            convertidas = list(reliquias.al_extraer(p, piezas, sitio_id=sitio_salida) or [])
        except Exception:
            registro.excepcion("expedicion", "al convertir las piezas en reliquias")
            convertidas = []
    restantes = list(piezas)
    for x in convertidas:
        for i, y in enumerate(restantes):
            if y is x or y == x:
                restantes.pop(i)
                break
    piezas = restantes
    total = sum(valor_botin(x) for x in piezas)
    est.botin_pendiente = []
    est.sitio_actual = ""
    est.sala_actual = ""
    est.turnos_restantes = 0
    horas = float(AJ("horas_salida"))
    p.pasar_horas(horas)
    trampas = _sub(p, "expedicion_trampas")
    if trampas is not None and hasattr(trampas, "al_pasar_horas"):
        trampas.al_pasar_horas(int(round(horas * 60)))
    est.stats = dict(est.stats)
    est.stats["extracciones"] = int(est.stats.get("extracciones", 0)) + 1
    est.stats["piezas"] = int(est.stats.get("piezas", 0)) + len(piezas)
    if total > 0:
        permiso = bool(getattr(getattr(p.j, "expedicion_intel", None), "permiso_arqueo", False))
        legal = permiso or not bool(cfg.get("protegido"))
        contenido.ingreso(p, "oficios" if legal else "bajos_fondos", total)
        p.dar_dinero(total)
        if not legal and hasattr(p, "delito"):
            p.delito(AJ.entero("calor_extraccion"), tr("expolio de ruinas"), siempre=True)
        p.decir(tr(AJ.frase("frases_extraer", n=len(piezas), euros=euros(total))), True)
    elif convertidas:
        p.decir(tr("Las piezas recuperadas pasan al inventario de reliquias ({n}).").format(n=len(convertidas)), True)
    else:
        p.decir(tr(AJ.frase("frases_extraer_vacio")), True)
    return total


def reiniciar_sitio(p, sitio_id="camara_norte"):
    cfg = _sitio_cfg(sitio_id)
    if cfg is None:
        return False
    est = _est(p)
    if est.sitio_actual == sitio_id:
        est.sitio_actual = ""
        est.sala_actual = ""
        est.turnos_restantes = 0
        est.botin_pendiente = []
    prog = dict(est.progreso_sitios)
    prog[sitio_id] = {"salas": {}, "atajos": [], "completado": False}
    est.progreso_sitios = prog
    p.decir(tr(AJ.frase("frases_reset", sitio=tr(cfg["nombre"]))), True)
    return True


def descripcion_sala(p, sala_id=None):
    est = _est(p)
    cfg = _sitio_cfg(est.sitio_actual)
    if cfg is None:
        return None
    sid = sala_id or est.sala_actual
    sala = cfg["salas"].get(sid)
    if sala is None:
        return None
    return {
        "sitio": cfg["id"], "sitio_nombre": cfg["nombre"], "sala": sid, "nombre": sala["nombre"],
        "piso": sala["piso"], "conexiones": list(sala["conexiones"]), "salida": bool(sala.get("salida")),
        "atajo": sid in _progreso(est, cfg["id"]).get("atajos", []), "estado": estado_sala(p, cfg["id"], sid),
        "descripcion": sala.get("descripcion", ""),
    }


def sitios_para_lugar(lugar=None):
    sitios = sitios_disponibles()
    if lugar is None:
        return sitios
    lid = str(getattr(lugar, "id", lugar) or "")
    tipo = str(getattr(lugar, "tipo", "") or "").lower()
    en_lugar = {k: v for k, v in sitios.items() if v.get("lugar") in ("", None) or v.get("lugar") in (lid, tipo)}
    return en_lugar or sitios


def menu_expedicion(p, lugar=None):
    """Menú accesible de exploración por nodos de salas y pisos."""
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = None

    def accion(fn):
        def hacer():
            fn()
            if m is not None:
                m.refrescar(False)
        return hacer

    def ops():
        est2 = _est(p)
        if not est2.sitio_actual:
            res = []
            for sid, sc in sitios_para_lugar(lugar).items():
                nom = tr(sc.get("nombre", sid))
                res.append(Opcion(tr("Entrar en {n} (nivel {p})").format(n=nom, p=sc.get("profundidad", 1)),
                                  accion(lambda sid=sid: entrar_sitio(p, sid)),
                                  ayuda=tr("Empieza una expedición privada en este sitio con turnos limitados.")))
                res.append(Opcion(tr("Reiniciar {n}").format(n=nom), accion(lambda sid=sid: reiniciar_sitio(p, sid)),
                                  ayuda=tr("Vuelve a dejar el sitio como recién descubierto.")))
            if not res:
                res.append(Opcion(tr("No hay sitios de expedición disponibles aquí."), lambda: None,
                                  ayuda=tr("Añade un sitio en la sección Sitios de expedición del editor o de un mod.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de exploración.")))
            return res
        cfg = _sitio_cfg(est2.sitio_actual)
        if cfg is None or est2.sala_actual not in cfg.get("salas", {}):
            return [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra el menú de exploración."))]
        sala = cfg["salas"][est2.sala_actual]
        sp = _progreso(est2, est2.sitio_actual)
        res = [Opcion(tr("Turnos restantes: {n}").format(n=int(est2.turnos_restantes)), lambda: None,
                      ayuda=tr("Cada paso o registro consume turnos antes de tener que salir."))]
        if sala.get("descripcion"):
            res.append(Opcion(tr(sala["descripcion"]), lambda: None, ayuda=tr("Descripción de la sala actual.")))
        for cid in sala.get("conexiones", []):
            if cid not in cfg["salas"]:
                continue
            nombre = tr(cfg["salas"][cid]["nombre"])
            piso = cfg["salas"][cid].get("piso", 0)
            res.append(Opcion(tr("Ir a {s} (nivel {p})").format(s=nombre, p=piso),
                              accion(lambda cid=cid: mover_a_sala(p, cid)),
                              ayuda=tr("Avanza a una sala conectada y gasta un turno.")))
        res.append(Opcion(tr("Registrar sala actual"), accion(lambda: registrar_sala(p)),
                          ayuda=tr("Recoge el botín de esta sala y desbloquea atajos.")))
        salida = bool(sala.get("salida")) or est2.sala_actual in sp.get("atajos", [])
        if salida:
            res.append(Opcion(tr("Extraer y salir ({n} piezas)").format(n=len(est2.botin_pendiente)),
                              accion(lambda: extraer_y_liquidar(p)),
                              ayuda=tr("Sales a la superficie y vendes lo reunido.")))
        else:
            res.append(Opcion(tr("Extraer y salir ({n} piezas)").format(n=len(est2.botin_pendiente)),
                              accion(lambda: None),
                              ayuda=tr("No puedes extraer aquí: vuelve a una sala con salida o desbloquea un atajo.")))
        trampas = _sub(p, "expedicion_trampas")
        if trampas is not None and hasattr(trampas, "opciones_sala"):
            try:
                res.extend(trampas.opciones_sala(est2.sala_actual))
            except Exception:
                registro.excepcion("expedicion", "al pedir las opciones de trampas de la sala")
        for nombre_sub in ("expedicion_reliquias", "expedicion_guardias"):
            sub = _sub(p, nombre_sub)
            if sub is not None and hasattr(sub, "opciones_expedicion"):
                try:
                    res.extend(sub.opciones_expedicion(p))
                except Exception:
                    registro.excepcion("expedicion", "al pedir las opciones de " + nombre_sub)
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
        return esta_activo(self.p)

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        if not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        try:
            tipos = {str(x).lower() for x in AJ("tipos_lugar")}
        except (KeyError, TypeError):
            tipos = {"cementerio", "ruinas", "museo", "descampado", "cripta"}
        es_recinto = museos.cementerio(l) is not None or museos.museo(l) is not None
        if tipo not in tipos and not es_recinto and str(l.id).lower() not in ("cementerio", "museo"):
            return []
        if not sitios_para_lugar(l):
            return []
        return [Opcion(tr("Exploración subterránea"), lambda: menu_expedicion(self.p, l),
                       ayuda=tr("Entra en cámaras subterráneas por salas y pisos, recoge piezas y extrae el botín."))]