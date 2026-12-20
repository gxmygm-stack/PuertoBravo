"""Inteligencia de sitios, prospección, permisos arqueológicos, facciones rivales y ganchos de serie.

- Catálogos en datos: `facciones_expedicion`, `sitios_intel`, `capitulos_expedicion` (con respaldo de serie).
- Rumores, fragmentos de mapa y descubrimiento de sitios; cada sitio guarda su progreso del jugador y del rival.
- Permisos legales con coste real y descuento por reputación; excavar un sitio protegido sin permiso genera delito.
- Carrera por sitio: el primero en llegar al 100 % se lo asegura; el jugador cobra recompensa auditada.
- Reputación con facciones (cerrada a -100..100, abierta a facciones de mods) y capítulos de serie con requisitos.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_intel", {
    "fragmentos_para_sitio": 3,
    "precio_permiso": 200,
    "avance_rival_turno": 15,
    "calor_sin_permiso": 8,
    "umbral_sitio": 100,
    "avance_jugador_turno": 25,
    "reputacion_min": -100,
    "reputacion_max": 100,
    "descuento_permiso_max_pct": 30,
    "reputacion_permiso_puntos": 100,
    "reputacion_explorar": 5,
}, {
    "frases_rumor": ["Recoges un rumor sobre un sitio subterráneo: «{pista}»."],
    "frases_fragmento": ["Encuentras un fragmento de mapa ({n}/{req})."],
    "frases_descubierto": ["Completas el mapa y localizas un nuevo sitio: «{sitio}»."],
    "frases_permiso": ["Obtienes un permiso legal de prospección por {euros}."],
    "frases_ya_permiso": ["Ya tienes un permiso de prospección en vigor."],
    "frases_rival": ["Un equipo rival avanza en {sitio} (progreso rival: {pct}%)."],
    "frases_rival_gana": ["El equipo rival se adelanta y asegura {sitio}."],
    "frases_explorar": ["Exploras {sitio}: progreso {pct}% (rival {rpct}%)."],
    "frases_sin_permiso": ["Excabas {sitio} sin permiso: la policía toma nota."],
    "frases_asegurado": ["Aseguras {sitio} y cobras la recompensa: {euros}."],
    "frases_ya_asegurado": ["{sitio} ya está asegurado."],
    "frases_sitio_perdido": ["{sitio} ya cayó en manos del equipo rival."],
    "frases_sitio_desconocido": ["Todavía no conoces ese sitio."],
    "frases_sin_dinero": ["No tienes dinero suficiente (hacen falta {euros})."],
    "frases_final": ["Gancho de serie activado: capítulo {cap}, facción dominante «{fac}»."],
    "frases_capitulo": ["Capítulo {cap}: {titulo}. {estado}"],
    "frases_capitulo_listo": ["Listo para jugarse."],
    "frases_capitulo_pendiente": ["Falta descubrir {sitio} o subir la reputación con {fac}."],
    "frases_capitulo_cobrado": ["Recompensa de capítulo ingresada: {euros}."],
})

_FACCIONES_BASE = (
    {"id": "arqueologia", "nombre": "Arqueología", "ayuda": "Equipo académico y museo; da permisos y financiación.",
     "tipo": "academica", "legal": True, "rep_inicial": 0},
    {"id": "autoridades", "nombre": "Autoridades", "ayuda": "Guardia civil y juzgado; vigilan los sitios protegidos.",
     "tipo": "legal", "legal": True, "rep_inicial": 0},
    {"id": "coleccionistas", "nombre": "Coleccionistas", "ayuda": "Compradores privados de piezas y antigüedades.",
     "tipo": "mercado", "legal": True, "rep_inicial": 0},
    {"id": "submundo", "nombre": "Submundo", "ayuda": "Redes de expolio, receptadores y guías clandestinos.",
     "tipo": "criminal", "legal": False, "rep_inicial": 0},
)
_SITIOS_BASE = (
    {"id": "cripta_sur", "nombre": "Cripta del sur", "ayuda": "Bóvedas subterráneas del cementerio viejo.",
     "tipo": "cripta", "protegido": True, "faccion": "arqueologia", "dificultad": 2, "recompensa": 180},
    {"id": "galeria_norte", "nombre": "Galería del norte", "ayuda": "Pasillos mineros sellados bajo la colina.",
     "tipo": "galeria", "protegido": True, "faccion": "arqueologia", "dificultad": 3, "recompensa": 260},
    {"id": "tuneles_puerto", "nombre": "Túneles del puerto", "ayuda": "Contrabando y sótanos olvidados junto al muelle.",
     "tipo": "tuneles", "protegido": False, "faccion": "submundo", "dificultad": 1, "recompensa": 140},
    {"id": "ruinas_camino", "nombre": "Ruinas del camino", "ayuda": "Restos de una calzada antigua a las afueras.",
     "tipo": "ruinas", "protegido": True, "faccion": "autoridades", "dificultad": 2, "recompensa": 200},
)
_CAPITULOS_BASE = (
    {"id": "cap_1", "numero": 1, "titulo": "El rumor del subsuelo", "ayuda": "Primer contacto con el expolio.",
     "sitio": "cripta_sur", "faccion": "arqueologia", "rep_minima": 0, "recompensa": 100},
    {"id": "cap_2", "numero": 2, "titulo": "La galería sellada", "ayuda": "Una excavación bajo la colina.",
     "sitio": "galeria_norte", "faccion": "arqueologia", "rep_minima": 15, "recompensa": 180},
    {"id": "cap_3", "numero": 3, "titulo": "Los túneles del puerto", "ayuda": "Contactos clandestinos y sótanos húmedos.",
     "sitio": "tuneles_puerto", "faccion": "submundo", "rep_minima": 10, "recompensa": 160},
    {"id": "cap_4", "numero": 4, "titulo": "El legado del camino", "ayuda": "Cerrar el caso ante las autoridades.",
     "sitio": "ruinas_camino", "faccion": "autoridades", "rep_minima": 20, "recompensa": 240},
)
FACCIONES = {f["id"]: dict(f) for f in _FACCIONES_BASE}
SITIOS = {s["id"]: dict(s) for s in _SITIOS_BASE}
CAPITULOS = {c["numero"]: dict(c) for c in _CAPITULOS_BASE}


def configurar(datos):
    """Carga facciones, sitios y capítulos desde los datos; los mods pueden añadir o redefinir por id."""
    AJ.configurar(datos)
    _cargar(FACCIONES, _FACCIONES_BASE, datos.get("facciones_expedicion"), "rep_inicial")
    _cargar(SITIOS, _SITIOS_BASE, datos.get("sitios_intel"), "dificultad", "recompensa")
    for f in FACCIONES.values():
        f["legal"] = bool(f.get("legal", True))
    for s in SITIOS.values():
        s["protegido"] = bool(s.get("protegido", True))
    CAPITULOS.clear()
    for c in _CAPITULOS_BASE:
        CAPITULOS[c["numero"]] = dict(c)
    for c in datos.get("capitulos_expedicion") or []:
        if not isinstance(c, dict):
            continue
        try:
            num = int(c.get("numero") or c.get("id", "").replace("cap_", ""))
        except (TypeError, ValueError):
            continue
        if num < 1:
            continue
        fila = dict(CAPITULOS.get(num, {"numero": num}))
        for k, v in c.items():
            if k in ("numero", "rep_minima", "recompensa"):
                try:
                    fila[k] = int(v)
                except (TypeError, ValueError):
                    pass
            elif isinstance(v, str):
                fila[k] = v.strip()
            else:
                fila[k] = v
        fila["numero"] = num
        fila.setdefault("id", f"cap_{num}")
        fila.setdefault("titulo", fila["id"])
        fila.setdefault("sitio", "")
        fila.setdefault("faccion", "arqueologia")
        fila.setdefault("rep_minima", 0)
        fila.setdefault("recompensa", 0)
        CAPITULOS[num] = fila


def _cargar(destino, base, lista, *numeros):
    destino.clear()
    for x in base:
        destino[x["id"]] = dict(x)
    for x in lista or []:
        if not isinstance(x, dict) or not str(x.get("id", "")).strip():
            continue
        ident = str(x["id"]).strip()
        fila = dict(destino.get(ident, {"id": ident}))
        for k, v in x.items():
            if k in numeros:
                try:
                    fila[k] = int(round(float(v)))
                except (TypeError, ValueError):
                    pass
            elif isinstance(v, str):
                fila[k] = v.strip()
            else:
                fila[k] = v
        if not fila.get("nombre"):
            fila["nombre"] = ident
        destino[ident] = fila


def facciones_disponibles():
    return list(FACCIONES.values())


def sitios_disponibles():
    return list(SITIOS.values())


def _est(p):
    return p.j.expedicion_intel


def _cobrar(p, coste):
    coste = max(0, int(coste))
    pagar = getattr(p, "pagar", None)
    if callable(pagar):
        return bool(pagar(coste))
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    return True


def _ingresar(p, n):
    n = max(0, int(n))
    if not n:
        return
    dar = getattr(p, "dar_dinero", None)
    if callable(dar):
        dar(n)
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + n


def _auditar(p, fuente, n, sitio):
    try:
        contenido.ingreso(p, fuente, n, motivo="expedicion_intel", sitio=sitio)
    except (AttributeError, TypeError, KeyError):
        pass


def _sitio(sitio_id):
    ident = str(sitio_id or "").strip()
    if not ident:
        return None
    conf = SITIOS.get(ident)
    if conf:
        return conf
    return {"id": ident, "nombre": ident, "ayuda": "", "tipo": "desconocido", "protegido": True,
            "faccion": "arqueologia", "dificultad": 1, "recompensa": 0}


def _progreso(p, sitio_id):
    est = _est(p)
    prog = dict(est.progreso_sitios or {})
    d = dict(prog.get(str(sitio_id)) or {})
    d.setdefault("fragmentos", 0)
    d.setdefault("jugador", 0)
    d.setdefault("rival", 0)
    d.setdefault("asegurado", False)
    d.setdefault("rival_gana", False)
    return prog, d


def _guardar_progreso(est, sitio_id, prog, d):
    prog = dict(prog)
    prog[str(sitio_id)] = d
    est.progreso_sitios = prog


def registrar_rumor(p, pista="cámara antigua al norte"):
    """Añade una pista o rumor al archivo de prospección."""
    pista = str(pista or "").strip()
    if not pista:
        return len(_est(p).rumores)
    est = _est(p)
    lista = list(est.rumores)
    lista.append(pista)
    est.rumores = lista
    p.decir(tr(AJ.frase("frases_rumor", pista=pista)))
    return len(lista)


def descubrir_sitio(p, sitio_id):
    """Marca un sitio como descubierto y devuelve su ficha."""
    sitio_id = str(sitio_id or "").strip()
    if not sitio_id:
        return None
    est = _est(p)
    desc = list(est.sitios_descubiertos)
    if sitio_id not in desc:
        desc.append(sitio_id)
        est.sitios_descubiertos = desc
    prog, d = _progreso(p, sitio_id)
    _guardar_progreso(est, sitio_id, prog, d)
    conf = _sitio(sitio_id)
    p.decir(tr(AJ.frase("frases_descubierto", sitio=tr(str(conf.get("nombre") or sitio_id)))))
    return conf


def sumar_fragmento_mapa(p, sitio_id="sitio_nuevo"):
    """Acumula fragmentos de mapa para un sitio; al completar el umbral lo descubre."""
    est = _est(p)
    sitio_id = str(sitio_id or "sitio_nuevo")
    prog, d = _progreso(p, sitio_id)
    d["fragmentos"] = int(d.get("fragmentos", 0)) + 1
    _guardar_progreso(est, sitio_id, prog, d)
    est.fragmentos_mapa = int(est.fragmentos_mapa) + 1
    req = max(1, AJ.entero("fragmentos_para_sitio"))
    if int(est.fragmentos_mapa) >= req:
        est.fragmentos_mapa = int(est.fragmentos_mapa) - req
        descubrir_sitio(p, sitio_id)
        return True
    p.decir(tr(AJ.frase("frases_fragmento", n=est.fragmentos_mapa, req=req)))
    return False


def precio_permiso(p=None):
    """Coste del permiso, con descuento según la reputación con Arqueología."""
    base = AJ.entero("precio_permiso")
    if p is None:
        return base
    rep = int((_est(p).reputacion_facciones or {}).get("arqueologia", 0))
    tope = max(0, AJ.entero("descuento_permiso_max_pct"))
    puntos = max(1, AJ.entero("reputacion_permiso_puntos"))
    desc = max(0, min(tope, int(max(0, rep) * tope / float(puntos))))
    return int(round(base * (100 - desc) / 100.0))


def comprar_permiso_arqueo(p):
    """Adquiere permiso oficial para evitar sanciones en sitios protegidos."""
    est = _est(p)
    if est.permiso_arqueo:
        p.decir(tr(AJ.frase("frases_ya_permiso")))
        return False
    coste = precio_permiso(p)
    if not _cobrar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=f"{coste} €")))
        return False
    est.permiso_arqueo = True
    ajustar_faccion(p, "arqueologia", 10)
    ajustar_faccion(p, "autoridades", 10)
    p.decir(tr(AJ.frase("frases_permiso", euros=f"{coste} €")))
    return True


def avanzar_rival(p, sitio_id="", puntos=None):
    """Avanza la presión de un equipo competidor; si llega al umbral, se asegura el sitio."""
    est = _est(p)
    paso = AJ.entero("avance_rival_turno") if puntos is None else max(0, int(puntos))
    umbral = max(1, AJ.entero("umbral_sitio"))
    if str(sitio_id or "").strip():
        sitio_id = str(sitio_id)
        prog, d = _progreso(p, sitio_id)
        if d.get("asegurado") or d.get("rival_gana"):
            return int(d.get("rival", 0))
        d["rival"] = min(umbral, int(d.get("rival", 0)) + paso)
        if int(d["rival"]) >= umbral:
            d["rival_gana"] = True
            p.decir(tr(AJ.frase("frases_rival_gana", sitio=tr(str(_sitio(sitio_id).get("nombre") or sitio_id)))))
        _guardar_progreso(est, sitio_id, prog, d)
        p.decir(tr(AJ.frase("frases_rival", sitio=tr(str(_sitio(sitio_id).get("nombre") or sitio_id)), pct=d["rival"])))
        return int(d["rival"])
    est.progreso_rival = min(umbral, int(est.progreso_rival) + paso)
    p.decir(tr(AJ.frase("frases_rival", sitio=tr("la zona"), pct=est.progreso_rival)))
    return est.progreso_rival


def explorar_sitio(p, sitio_id, turnos=1):
    """Avanza el progreso del jugador en un sitio descubierto; compite con el rival y cobra la recompensa."""
    sitio_id = str(sitio_id or "").strip()
    conf = _sitio(sitio_id)
    est = _est(p)
    if not sitio_id or sitio_id not in list(est.sitios_descubiertos or []):
        p.decir(tr(AJ.frase("frases_sitio_desconocido")))
        return False
    prog, d = _progreso(p, sitio_id)
    if d.get("rival_gana"):
        p.decir(tr(AJ.frase("frases_sitio_perdido", sitio=tr(str(conf.get("nombre") or sitio_id)))))
        return False
    if d.get("asegurado") or sitio_id in list(est.sitios_asegurados or []):
        p.decir(tr(AJ.frase("frases_ya_asegurado", sitio=tr(str(conf.get("nombre") or sitio_id)))))
        return False
    legal = bool(conf.get("protegido", True))
    permiso = bool(est.permiso_arqueo)
    if legal and not permiso:
        p.decir(tr(AJ.frase("frases_sin_permiso", sitio=tr(str(conf.get("nombre") or sitio_id)))))
        delito = getattr(p, "delito", None)
        if callable(delito):
            delito(AJ.entero("calor_sin_permiso"), tr("excavación sin permiso en {sitio}").format(
                sitio=tr(str(conf.get("nombre") or sitio_id))), siempre=True)
        ajustar_faccion(p, "autoridades", -AJ.entero("reputacion_explorar"))
    umbral = max(1, AJ.entero("umbral_sitio"))
    paso = max(0, AJ.entero("avance_jugador_turno")) * max(1, int(turnos))
    d["jugador"] = min(umbral, int(d.get("jugador", 0)) + paso)
    if int(d["jugador"]) >= umbral:
        d["asegurado"] = True
        _guardar_progreso(est, sitio_id, prog, d)
        lista = list(est.sitios_asegurados or [])
        if sitio_id not in lista:
            lista.append(sitio_id)
        est.sitios_asegurados = lista
        premio = max(0, int(conf.get("recompensa", 0) or 0))
        _ingresar(p, premio)
        if premio:
            _auditar(p, "oficios" if (legal and permiso) else "bajos_fondos", premio, sitio_id)
        fac = str(conf.get("faccion") or "")
        if fac:
            ajustar_faccion(p, fac, AJ.entero("reputacion_explorar") if (legal and permiso) else -AJ.entero("reputacion_explorar"))
        p.decir(tr(AJ.frase("frases_asegurado", sitio=tr(str(conf.get("nombre") or sitio_id)), euros=f"{premio} €")))
        return True
    _guardar_progreso(est, sitio_id, prog, d)
    p.decir(tr(AJ.frase("frases_explorar", sitio=tr(str(conf.get("nombre") or sitio_id)),
                        pct=d["jugador"], rpct=d.get("rival", 0))))
    return False


def ajustar_faccion(p, faccion, delta):
    """Actualiza la reputación con cualquier facción definida por datos o mods (sin lista cerrada)."""
    fac = str(faccion or "").strip()
    if not fac:
        return False
    est = _est(p)
    rep = dict(est.reputacion_facciones)
    lo, hi = AJ.entero("reputacion_min"), AJ.entero("reputacion_max")
    rep[fac] = max(lo, min(hi, int(rep.get(fac, 0)) + int(delta)))
    est.reputacion_facciones = rep
    return True


def capitulo(p, numero=None):
    """Devuelve la ficha de capítulo (por defecto el actual)."""
    num = int(_est(p).capitulo_serie if numero is None else numero)
    conf = CAPITULOS.get(num)
    if conf:
        return dict(conf)
    return {"id": f"cap_{num}", "numero": num, "titulo": tr("Capítulo {n}").format(n=num), "ayuda": "",
            "sitio": "", "faccion": str(faccion_dominante(p) or "arqueologia"), "rep_minima": 0, "recompensa": 0}


def faccion_dominante(p):
    rep = _est(p).reputacion_facciones or {}
    return max(rep, key=lambda k: rep[k]) if rep else "arqueologia"


def capitulo_disponible(p, conf=None):
    """Comprueba si el capítulo cumple sus requisitos de sitio descubierto/museo y reputación."""
    conf = conf or capitulo(p)
    est = _est(p)
    sitio = str(conf.get("sitio") or "")
    if sitio and sitio not in list(est.sitios_descubiertos or []):
        return False
    fac = str(conf.get("faccion") or "")
    if fac and int((est.reputacion_facciones or {}).get(fac, 0)) < int(conf.get("rep_minima", 0) or 0):
        return False
    return True


def gancho_capitulo(p, siguiente=True):
    """Avanza o consulta el estado narrativo; paga una vez la recompensa de capítulos disponibles."""
    est = _est(p)
    if siguiente:
        est.capitulo_serie = int(est.capitulo_serie) + 1
    conf = capitulo(p)
    num = int(conf["numero"])
    disponible = capitulo_disponible(p, conf)
    conf_sitio = _sitio(conf.get("sitio")) or {"nombre": ""}
    estado = tr(AJ.frase("frases_capitulo_listo" if disponible else "frases_capitulo_pendiente",
                         sitio=tr(str(conf_sitio.get("nombre") or conf.get("sitio") or "")),
                         fac=tr(str((FACCIONES.get(str(conf.get("faccion") or "")) or {}).get("nombre") or conf.get("faccion") or ""))))
    cobrados = list(est.capitulos_cobrados or [])
    premio = max(0, int(conf.get("recompensa", 0) or 0))
    if disponible and num not in cobrados:
        cobrados.append(num)
        est.capitulos_cobrados = cobrados
        if premio:
            _ingresar(p, premio)
            _auditar(p, "oficios", premio, str(conf.get("sitio") or ""))
            p.decir(tr(AJ.frase("frases_capitulo_cobrado", euros=f"{premio} €")))
    p.decir(tr(AJ.frase("frases_final", cap=num, fac=tr(str(faccion_dominante(p))))))
    p.decir(tr(AJ.frase("frases_capitulo", cap=num, titulo=tr(str(conf.get("titulo") or "")), estado=estado)))
    return {"capitulo": num, "faccion_dominante": faccion_dominante(p), "titulo": conf.get("titulo", ""),
            "sitio": conf.get("sitio", ""), "recompensa": premio, "disponible": disponible}


def resumen_intel(p):
    est = _est(p)
    return tr("{n} sitio(s) descubierto(s), {a} asegurado(s), permiso: {p}.").format(
        n=len(est.sitios_descubiertos or []), a=len(est.sitios_asegurados or []),
        p=tr("sí") if est.permiso_arqueo else tr("no"))


def _abrir_menu_exp(p, titulo, opciones):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = None

    def _hacer(fn):
        def _f():
            fn()
            if m is not None:
                m.refrescar(False)
        return _f

    ops = [Opcion(label, _hacer(fn), ayuda=ayuda) for label, fn, ayuda in opciones]
    m = Menu(app, titulo, ops)
    app.abrir(m)
    return m


def menu_sitios(p):
    est = _est(p)
    opciones = []
    for sitio_id in list(est.sitios_descubiertos or []):
        conf = _sitio(sitio_id)
        prog, d = _progreso(p, sitio_id)
        nombre = tr(str(conf.get("nombre") or sitio_id))
        estado = tr("asegurado") if d.get("asegurado") else (tr("perdido ante el rival") if d.get("rival_gana") else
                                                              tr("jugador {j}% / rival {r}%").format(j=d.get("jugador", 0), r=d.get("rival", 0)))
        opciones.append((tr("Explorar {sitio} ({estado})").format(sitio=nombre, estado=estado),
                         (lambda sid=sitio_id: explorar_sitio(p, sid)),
                         tr(str(conf.get("ayuda") or "Avanza en la prospección de este sitio."))))
    if not opciones:
        opciones.append((tr("Registrar rumor de exploración"),
                         lambda: registrar_rumor(p, tr("Pista registrada en la comarca")),
                         tr("Apunta un rumor útil para descubrir nuevos sitios de expedición.")))
    return _abrir_menu_exp(p, tr("Sitios conocidos ({n})").format(n=len(est.sitios_descubiertos or [])), opciones)


def menu_intel(p):
    """Menú accesible de prospección, permisos, sitios y facciones."""
    est = _est(p)
    coste = precio_permiso(p)
    opciones = [
        (tr("Registrar rumor de exploración"),
         lambda: registrar_rumor(p, tr("Pista registrada en la comarca")),
         tr("Apunta un rumor útil para descubrir nuevos sitios de expedición.")),
        (tr("Solicitar permiso arqueológico ({euros})").format(euros=f"{coste} €"),
         lambda: comprar_permiso_arqueo(p),
         tr("Tramita un permiso legal para excavar o prospectar zonas protegidas.")),
        (tr("Ver sitios conocidos ({n})").format(n=len(est.sitios_descubiertos or [])),
         lambda: menu_sitios(p),
         tr("Consulta el progreso de cada sitio frente al equipo rival.")),
        (tr("Avanzar equipo rival ({p}%)").format(p=est.progreso_rival),
         lambda: avanzar_rival(p),
         tr("Observa y avanza el progreso del equipo rival por la zona.")),
        (tr("Consultar capítulo {c}").format(c=capitulo(p)["numero"]),
         lambda: gancho_capitulo(p, False),
         tr("Revisa el capítulo actual, sus requisitos y su recompensa.")),
        (tr("Avanzar al siguiente capítulo"),
         lambda: gancho_capitulo(p, True),
         tr("Pasa al siguiente capítulo de la serie y cobra su recompensa si está disponible.")),
    ]
    for fac in facciones_disponibles():
        rep = int((est.reputacion_facciones or {}).get(str(fac["id"]), 0))
        opciones.append((tr("Reputación con {fac}: {rep}").format(fac=tr(str(fac.get("nombre") or fac["id"])), rep=rep),
                         (lambda f=str(fac["id"]): None),
                         tr(str(fac.get("ayuda") or "Facción de la red de prospección."))))
    return _abrir_menu_exp(p, tr("Prospección, permisos y facciones"), opciones)


@registrar
class ExpedicionIntel(Subsistema):
    nombre = "expedicion_intel"

    def si(self):
        return bool(self.p.cfg["expedicion_intel"]) and contenido.permite(self.p, "expedicion_intel")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        ident = str(getattr(l, "id", "") or "").lower()
        if tipo not in ("museo", "cementerio", "bar", "ruinas", "monumento") and ident not in ("museo", "cementerio", "cripta"):
            return []
        return [Opcion(tr("Prospección, permisos y facciones"), lambda: menu_intel(p),
                       ayuda=tr("Rumores, fragmentos de mapa, permisos legales, equipos rivales y facciones."))]