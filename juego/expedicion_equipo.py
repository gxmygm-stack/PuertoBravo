"""Equipo de expedición y logística: roles, salarios, moral, carga, órdenes y suministros de campo.

- Roles y órdenes definidos en los datos (`roles_expedicion`, `ordenes_expedicion`, `suministros_expedicion`),
  con los de serie como respaldo para partidas y mods antiguos.
- Reclutamiento con coste real, nómina diaria, moral y lealtad, capacidad de carga combinada, reparto del botín
  con parte acordada, órdenes de campo, raciones y botiquín.
- Los miembros pueden ser ayudantes contratados, gente de tu banda o tu perro; cada uno cuenta con su origen.
- Todo el gasto sale del dinero del jugador y el botín se declara con `contenido.ingreso`, para que funcione
  igual sin conexión y en servidor.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_equipo", {
    "salario_base": 60,
    "carga_base_miembro": 15,
    "carga_extra_porteador": 20,
    "moral_baja_umbral": 30,
    "precio_racion": 12,
    "carga_inicial": 20,
    "moral_inicial": 80,
    "moral_max": 100,
    "parte_pct_defecto": 10,
    "reparto_tope_pct": 80,
    "sueldo_diario_pct": 10,
    "moral_sin_racion": 10,
    "moral_sin_sueldo": 15,
}, {
    "frases_reclutar": ["Reclutas a {nombre} con el rol de {rol} (coste {euros})."],
    "frases_orden": ["El equipo pasa a la orden: {orden}."],
    "frases_raciones": ["Consumes 1 ración de campamento. Raciones restantes: {r}."],
    "frases_sin_raciones": ["No quedan raciones: baja la moral del equipo."],
    "frases_sobrecarga": ["Sobrecarga detectada ({c}/{max} kg). Asigna un porteador o descarga piezas."],
    "frases_despedir": ["{nombre} deja el equipo de expedición."],
    "frases_sin_dinero": ["No tienes dinero suficiente (hacen falta {euros})."],
    "frases_compra": ["Compras {n} × {nombre} por {euros}."],
    "frases_suministro": ["Usas {nombre}."],
    "frases_sin_suministro": ["No te queda {nombre}."],
    "frases_dia": ["Pasa un día de expedición: {raciones} raciones, {euros} de nómina."],
    "frases_sin_sueldo": ["No puedes pagar la nómina completa ({euros}): cae la moral del equipo."],
    "frases_botin": ["Reparto del botín: {bruto} €; al equipo {equipo} €; para ti {neto} €."],
    "frases_integrar": ["{nombre} se suma a la expedición como {rol}."],
    "frases_cura": ["{nombre} se recupera con el botiquín."],
    "frases_nada": ["No hay nada que hacer."],
})

# Catálogos de respaldo; `configurar` los sustituye por los de los datos y suma los de los mods.
_ROLES_BASE = (
    {"id": "lider", "nombre": "Líder de expedición", "ayuda": "Coordina al grupo y sostiene la moral.",
     "salario_pct": 150, "parte_pct": 20, "carga_extra": 0, "bono_moral": 10, "bono_exploracion": 5,
     "bono_combate": 5, "bono_mecanismos": 0, "bono_medico": 0, "bono_carga": 0},
    {"id": "reconocimiento", "nombre": "Explorador", "ayuda": "Abre camino, busca pistas y vigila el terreno.",
     "salario_pct": 100, "parte_pct": 10, "carga_extra": 0, "bono_moral": 0, "bono_exploracion": 15,
     "bono_combate": 0, "bono_mecanismos": 5, "bono_medico": 0, "bono_carga": 0},
    {"id": "combate", "nombre": "Guardaespaldas", "ayuda": "Cubre la retaguardia y aguanta el choque.",
     "salario_pct": 125, "parte_pct": 15, "carga_extra": 0, "bono_moral": 0, "bono_exploracion": 0,
     "bono_combate": 20, "bono_mecanismos": 0, "bono_medico": 0, "bono_carga": 0},
    {"id": "mecanismos", "nombre": "Experto en mecanismos", "ayuda": "Detecta y desarma trampas y cerraduras.",
     "salario_pct": 110, "parte_pct": 15, "carga_extra": 0, "bono_moral": 0, "bono_exploracion": 0,
     "bono_combate": 0, "bono_mecanismos": 20, "bono_medico": 0, "bono_carga": 0},
    {"id": "medico", "nombre": "Médico de campaña", "ayuda": "Atiende heridas y reduce las bajas.",
     "salario_pct": 115, "parte_pct": 15, "carga_extra": 5, "bono_moral": 0, "bono_exploracion": 0,
     "bono_combate": 0, "bono_mecanismos": 0, "bono_medico": 20, "bono_carga": 0},
    {"id": "carga", "nombre": "Porteador", "ayuda": "Lleva el peso del botín y los suministros.",
     "salario_pct": 80, "parte_pct": 10, "carga_extra": 20, "bono_moral": 0, "bono_exploracion": 0,
     "bono_combate": 0, "bono_mecanismos": 0, "bono_medico": 0, "bono_carga": 10},
)
_ORDENES_BASE = (
    {"id": "esperar", "nombre": "Esperar", "ayuda": "El equipo descansa y recupera moral.",
     "moral_dia": 2, "bono_exploracion": 0, "bono_combate": 0, "bono_mecanismos": 0, "bono_carga": 0, "bono_retirada": 0},
    {"id": "explorar", "nombre": "Explorar", "ayuda": "Reconocer el terreno y buscar pistas.",
     "moral_dia": -1, "bono_exploracion": 10, "bono_combate": 0, "bono_mecanismos": 0, "bono_carga": 0, "bono_retirada": 0},
    {"id": "escoltar", "nombre": "Escoltar", "ayuda": "Cerrar filas y proteger al grupo.",
     "moral_dia": 0, "bono_exploracion": 0, "bono_combate": 10, "bono_mecanismos": 0, "bono_carga": 0, "bono_retirada": 0},
    {"id": "cargar", "nombre": "Cargar", "ayuda": "Repartir el peso del equipo y del botín.",
     "moral_dia": -1, "bono_exploracion": 0, "bono_combate": 0, "bono_mecanismos": 0, "bono_carga": 15, "bono_retirada": 0},
    {"id": "retirar", "nombre": "Retirarse", "ayuda": "Asegurar la salida y cubrir la huida.",
     "moral_dia": 0, "bono_exploracion": 0, "bono_combate": 0, "bono_mecanismos": 0, "bono_carga": 0, "bono_retirada": 15},
)
_SUMINISTROS_BASE = (
    {"id": "racion", "nombre": "Ración de campaña", "ayuda": "Mantiene la moral del equipo un día.",
     "precio": 12, "tipo": "racion", "efecto": 1},
    {"id": "botiquin", "nombre": "Botiquín de campaña", "ayuda": "Cura a un miembro herido.",
     "precio": 45, "tipo": "curacion", "efecto": 25},
    {"id": "vendas", "nombre": "Vendas", "ayuda": "Cura heridas leves de un miembro.",
     "precio": 15, "tipo": "curacion", "efecto": 10},
    {"id": "bengala", "nombre": "Bengala de señal", "ayuda": "Señala la salida o pide auxilio.",
     "precio": 20, "tipo": "senal", "efecto": 1},
)
ROLES = {r["id"]: dict(r) for r in _ROLES_BASE}
ORDENES = {o["id"]: dict(o) for o in _ORDENES_BASE}
SUMINISTROS = {s["id"]: dict(s) for s in _SUMINISTROS_BASE}
_CAMPO_BONOS = ("bono_moral", "bono_exploracion", "bono_combate", "bono_mecanismos", "bono_medico", "bono_carga", "bono_retirada")


def configurar(datos):
    """Carga ajustes, roles, órdenes y suministros de los datos (los mods pueden añadir o redefinir por id)."""
    AJ.configurar(datos)
    _cargar_catalogo(ROLES, _ROLES_BASE, datos.get("roles_expedicion"), "salario_pct", "parte_pct", "carga_extra", *_CAMPO_BONOS)
    _cargar_catalogo(ORDENES, _ORDENES_BASE, datos.get("ordenes_expedicion"), "moral_dia", "bono_exploracion", "bono_combate",
                     "bono_mecanismos", "bono_carga", "bono_retirada")
    _cargar_catalogo(SUMINISTROS, _SUMINISTROS_BASE, datos.get("suministros_expedicion"), "precio", "efecto")


def _entero(x, serie=0):
    try:
        return int(round(float(x)))
    except (TypeError, ValueError):
        return int(serie)


def _cargar_catalogo(destino, base, lista, *numeros):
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
                fila[k] = _entero(v, destino.get(ident, {}).get(k, 0))
            elif isinstance(v, str):
                fila[k] = v.strip()
            else:
                fila[k] = v
        if not fila.get("nombre"):
            fila["nombre"] = ident
        destino[ident] = fila


def roles_disponibles():
    return list(ROLES.values())


def ordenes_disponibles():
    return list(ORDENES.values())


def suministros_disponibles():
    return list(SUMINISTROS.values())


def _est(p):
    return p.j.expedicion_equipo


def _activo(p):
    try:
        return bool(p.cfg["expedicion_equipo"]) and contenido.permite(p, "expedicion_equipo")
    except (KeyError, TypeError, AttributeError):
        return True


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


def _coste_reclutar(rol):
    conf = ROLES.get(rol) or {}
    return int(round(AJ.n["salario_base"] * max(0, _entero(conf.get("salario_pct", 100), 100)) / 100.0))


def _sueldo_diario(rol):
    return int(round(_coste_reclutar(rol) * max(0.0, AJ.n["sueldo_diario_pct"]) / 100.0))


def _recalcular_moral(est):
    if not est.miembros:
        return
    total = sum(max(0, min(100, _entero(m.get("moral", AJ.entero("moral_inicial")), AJ.entero("moral_inicial")))) for m in est.miembros)
    est.moral_media = int(round(total / float(len(est.miembros))))


def ajustar_moral(p, delta):
    """Suma o resta moral a todos los miembros y actualiza la media."""
    est = _est(p)
    for m in est.miembros:
        m["moral"] = max(0, min(100, _entero(m.get("moral", AJ.entero("moral_inicial")), AJ.entero("moral_inicial")) + int(delta)))
    if est.miembros:
        _recalcular_moral(est)
    else:
        est.moral_media = max(0, min(100, int(est.moral_media) + int(delta)))


def capacidad_carga(p):
    """Calcula la carga máxima según el equipo y los porteadores."""
    est = _est(p)
    total = AJ.entero("carga_inicial")
    for m in est.miembros:
        total += AJ.entero("carga_base_miembro")
        conf = ROLES.get(str(m.get("rol", "")), {})
        total += _entero(conf.get("carga_extra", 0)) + int(m.get("carga_extra", 0) or 0)
    return total


def bonos_equipo(p):
    """Bonos agregados de roles, orden vigente y perro explorador; la moral baja los reduce a la mitad."""
    est = _est(p)
    total = {k: 0 for k in _CAMPO_BONOS}
    for m in est.miembros:
        conf = ROLES.get(str(m.get("rol", "")), {})
        for k in _CAMPO_BONOS:
            total[k] += _entero(conf.get(k, 0))
        origen = m.get("origen") or {}
        if isinstance(origen, dict) and origen.get("tipo") == "perro":
            total["bono_exploracion"] += 10
            total["bono_combate"] += 5
            total["bono_mecanismos"] += 5
    orden = ORDENES.get(str(est.orden_actual), {})
    for k in _CAMPO_BONOS:
        total[k] += _entero(orden.get(k, 0))
    if int(est.moral_media) < AJ.entero("moral_baja_umbral"):
        total = {k: int(round(v * 0.5)) for k, v in total.items()}
    return total


def reclutar_miembro(p, nombre, rol="reconocimiento", parte_pct=None):
    """Añade un miembro con cualquier rol (de serie o definido por un mod), cobrando su contratación."""
    nombre = str(nombre or "").strip()
    rol = str(rol or "").strip()
    if not nombre or not rol:
        return False
    coste = _coste_reclutar(rol)
    if not _cobrar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=f"{coste} €")))
        return False
    est = _est(p)
    conf = ROLES.get(rol, {})
    try:
        parte = int(conf.get("parte_pct", AJ.entero("parte_pct_defecto")) if parte_pct is None else parte_pct)
    except (TypeError, ValueError):
        parte = AJ.entero("parte_pct_defecto")
    miembros = list(est.miembros)
    usados = {str(m.get("id", "")) for m in miembros if isinstance(m, dict)}
    n = 1
    while f"m{n}" in usados:
        n += 1
    miembros.append({
        "id": f"m{n}", "nombre": nombre, "rol": rol, "moral": AJ.entero("moral_inicial"),
        "parte_pct": max(0, parte), "herido": False, "origen": {"tipo": "contrato"},
    })
    est.miembros = miembros
    _recalcular_moral(est)
    p.decir(tr(AJ.frase("frases_reclutar", nombre=nombre, rol=tr(str(conf.get("nombre") or rol)), euros=f"{coste} €")))
    return True


def _buscar_miembro(est, ref):
    for i, m in enumerate(est.miembros):
        if isinstance(m, dict) and (str(m.get("id", "")) == str(ref) or str(m.get("nombre", "")) == str(ref) or i == ref):
            return i, m
    return -1, None


def despedir_miembro(p, ref):
    """Despide a un miembro por id, nombre o índice; si vino de la banda o es el perro, vuelve a su sitio."""
    est = _est(p)
    i, m = _buscar_miembro(est, ref)
    if m is None:
        return False
    est.miembros = [x for j, x in enumerate(est.miembros) if j != i]
    origen = m.get("origen") or {}
    if isinstance(origen, dict) and origen.get("tipo") == "banda":
        liberar = getattr(p.j, "banda_gente", None)
        if isinstance(liberar, list):
            for g in liberar:
                if isinstance(g, dict) and str(g.get("id", "")) == str(origen.get("ref", "")):
                    g["en_expedicion"] = False
    _recalcular_moral(est)
    p.decir(tr(AJ.frase("frases_despedir", nombre=m.get("nombre", "?"))))
    return True


def integrar_gente_banda(p, ref, rol="combate", parte_pct=None):
    """Incorpora a alguien de tu banda (por índice o id) sin pagar contratación."""
    gente = getattr(p.j, "banda_gente", None)
    if not isinstance(gente, list):
        return False
    objetivo = None
    for i, g in enumerate(gente):
        if isinstance(g, dict) and (i == ref or str(g.get("id", "")) == str(ref)):
            objetivo = g
            break
    if objetivo is None or objetivo.get("en_expedicion"):
        return False
    nombre = str(objetivo.get("n") or objetivo.get("nombre") or "").strip()
    rol = str(rol or "").strip()
    if not nombre or not rol:
        return False
    est = _est(p)
    if any(isinstance(m, dict) and (m.get("origen") or {}).get("tipo") == "banda"
           and str((m.get("origen") or {}).get("ref", "")) == str(objetivo.get("id", ref)) for m in est.miembros):
        return False
    conf = ROLES.get(rol, {})
    parte = conf.get("parte_pct", AJ.entero("parte_pct_defecto")) if parte_pct is None else parte_pct
    est.miembros = list(est.miembros) + [{
        "id": f"b_{objetivo.get('id', ref)}", "nombre": nombre, "rol": rol, "moral": AJ.entero("moral_inicial"),
        "parte_pct": max(0, _entero(parte, AJ.entero("parte_pct_defecto"))), "herido": False,
        "origen": {"tipo": "banda", "ref": objetivo.get("id", ref)},
    }]
    objetivo["en_expedicion"] = True
    _recalcular_moral(est)
    p.decir(tr(AJ.frase("frases_integrar", nombre=nombre, rol=tr(str(conf.get("nombre") or rol)))))
    return True


def incorporar_perro(p, rol="reconocimiento"):
    """Suma al perro de casa como explorador (sin sueldo ni parte del botín)."""
    nombre = str(getattr(p.j, "perro", "") or "").strip()
    if not nombre:
        return False
    est = _est(p)
    if any(isinstance(m, dict) and (m.get("origen") or {}).get("tipo") == "perro" for m in est.miembros):
        return False
    conf = ROLES.get(str(rol), {})
    est.miembros = list(est.miembros) + [{
        "id": "perro", "nombre": nombre, "rol": str(rol), "moral": 100, "parte_pct": 0,
        "herido": False, "origen": {"tipo": "perro"},
    }]
    _recalcular_moral(est)
    p.decir(tr(AJ.frase("frases_integrar", nombre=nombre, rol=tr(str(conf.get("nombre") or rol)))))
    return True


def dar_orden(p, orden="escoltar"):
    """Fija la orden táctica vigente (de serie o definida por un mod)."""
    orden = str(orden or "").strip()
    if not orden:
        return False
    _est(p).orden_actual = orden
    conf = ORDENES.get(orden, {})
    p.decir(tr(AJ.frase("frases_orden", orden=tr(str(conf.get("nombre") or orden)))))
    return True


def cargar_peso(p, kg):
    """Comprueba y suma carga al inventario de expedición."""
    est = _est(p)
    nuevo = int(est.carga_actual) + max(0, int(kg))
    cap = capacidad_carga(p)
    if nuevo > cap:
        p.decir(tr(AJ.frase("frases_sobrecarga", c=nuevo, max=cap)))
        return False
    est.carga_actual = nuevo
    return True


def descargar_peso(p, kg):
    """Descarga peso del inventario de expedición."""
    est = _est(p)
    est.carga_actual = max(0, int(est.carga_actual) - max(0, int(kg)))
    return True


def consumir_racion(p, n=1):
    """Consume raciones; si faltan, penaliza la moral."""
    est = _est(p)
    n = max(1, int(n))
    if int(est.raciones) >= n:
        est.raciones = int(est.raciones) - n
        p.decir(tr(AJ.frase("frases_raciones", r=est.raciones)))
        return True
    est.raciones = 0
    ajustar_moral(p, -AJ.entero("moral_sin_racion"))
    p.decir(tr(AJ.frase("frases_sin_raciones")))
    return False


def comprar_racion(p, n=1):
    """Compra raciones al precio de los ajustes."""
    n = max(1, int(n))
    coste = AJ.entero("precio_racion") * n
    if not _cobrar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=f"{coste} €")))
        return False
    est = _est(p)
    est.raciones = int(est.raciones) + n
    nombre = str((SUMINISTROS.get("racion") or {}).get("nombre") or "Ración de campaña")
    p.decir(tr(AJ.frase("frases_compra", n=n, nombre=tr(nombre), euros=f"{coste} €")))
    return True


def comprar_suministro(p, ident, n=1):
    """Compra un suministro del catálogo y lo guarda en la mochila de expedición."""
    conf = SUMINISTROS.get(str(ident))
    n = max(1, int(n))
    if not conf:
        return False
    coste = _entero(conf.get("precio", 0)) * n
    if not _cobrar(p, coste):
        p.decir(tr(AJ.frase("frases_sin_dinero", euros=f"{coste} €")))
        return False
    est = _est(p)
    if conf.get("tipo") == "racion":
        est.raciones = int(est.raciones) + n * max(1, _entero(conf.get("efecto", 1), 1))
    else:
        suministros = dict(est.suministros or {})
        suministros[str(ident)] = int(suministros.get(str(ident), 0) or 0) + n
        est.suministros = suministros
    p.decir(tr(AJ.frase("frases_compra", n=n, nombre=tr(str(conf.get("nombre") or ident)), euros=f"{coste} €")))
    return True


def usar_suministro(p, ident):
    """Gasta un suministro: cura a un herido, lo deja listo o gasta una bengala."""
    conf = SUMINISTROS.get(str(ident))
    if not conf or conf.get("tipo") == "racion":
        return False
    est = _est(p)
    suministros = dict(est.suministros or {})
    if int(suministros.get(str(ident), 0) or 0) <= 0:
        p.decir(tr(AJ.frase("frases_sin_suministro", nombre=tr(str(conf.get("nombre") or ident)))))
        return False
    suministros[str(ident)] = int(suministros.get(str(ident), 0)) - 1
    est.suministros = suministros
    if conf.get("tipo") == "curacion":
        herido = next((m for m in est.miembros if m.get("herido")), None)
        if herido is not None:
            herido["herido"] = False
            herido["moral"] = min(100, _entero(herido.get("moral", AJ.entero("moral_inicial")), AJ.entero("moral_inicial")) + 5)
            _recalcular_moral(est)
            p.decir(tr(AJ.frase("frases_cura", nombre=herido.get("nombre", "?"))))
        else:
            p.decir(tr(AJ.frase("frases_suministro", nombre=tr(str(conf.get("nombre") or ident)))))
    else:
        p.decir(tr(AJ.frase("frases_suministro", nombre=tr(str(conf.get("nombre") or ident)))))
    return True


def reparto_neto(p, botin_total):
    """Calcula cuánto queda tras repartir la parte acordada al equipo."""
    pct = sum(int(m.get("parte_pct", 0)) for m in _est(p).miembros)
    pct = min(AJ.entero("reparto_tope_pct"), max(0, pct))
    return int(round(max(0, botin_total) * (100 - pct) / 100.0))


def repartir_botin(p, botin_total, auditar=True):
    """Reparte el botín entre el equipo y el protagonista, ingresando la parte del protagonista y auditándola."""
    try:
        bruto = max(0, int(round(float(botin_total))))
    except (TypeError, ValueError):
        return 0
    if bruto <= 0:
        return 0
    est = _est(p)
    neto = reparto_neto(p, bruto)
    equipo = bruto - neto
    _ingresar(p, neto)
    if auditar:
        try:
            contenido.ingreso(p, "bajos_fondos", neto, motivo="botin_expedicion")
        except (AttributeError, TypeError, KeyError):
            pass
    est.botin_repartido = int(getattr(est, "botin_repartido", 0) or 0) + bruto
    p.decir(tr(AJ.frase("frases_botin", bruto=f"{bruto} €", equipo=f"{equipo} €", neto=f"{neto} €")))
    return neto


def avanzar_dia(p, horas=True):
    """Avanza un día de expedición: raciones, nómina diaria, moral por orden y cansancio."""
    est = _est(p)
    if not est.miembros:
        p.decir(tr(AJ.frase("frases_nada")))
        return False
    raciones = 1
    consumir_racion(p, raciones)
    sueldos = sum(_sueldo_diario(str(m.get("rol", ""))) for m in est.miembros if (m.get("origen") or {}).get("tipo") != "perro")
    pagado = True
    if sueldos > 0 and not _cobrar(p, sueldos):
        pagado = False
        ajustar_moral(p, -AJ.entero("moral_sin_sueldo"))
        p.decir(tr(AJ.frase("frases_sin_sueldo", euros=f"{sueldos} €")))
    conf = ORDENES.get(str(est.orden_actual), {})
    delta = _entero(conf.get("moral_dia", 0))
    if delta:
        ajustar_moral(p, delta)
    est.stats = dict(est.stats or {})
    est.stats["dias"] = int(est.stats.get("dias", 0)) + 1
    p.decir(tr(AJ.frase("frases_dia", raciones=raciones, euros=f"{sueldos} €")))
    if horas:
        pasar = getattr(p, "pasar_horas", None)
        if callable(pasar):
            pasar(24)
    return pagado


def resumen_equipo(p):
    """Texto breve con el estado del equipo, para menús y registros."""
    est = _est(p)
    if not est.miembros:
        return tr("Sin miembros en la expedición.")
    return tr("{n} miembros, moral {m}, carga {c}/{max} kg, orden: {o}.").format(
        n=len(est.miembros), m=est.moral_media, c=est.carga_actual, max=capacidad_carga(p),
        o=tr(str((ORDENES.get(str(est.orden_actual)) or {}).get("nombre") or est.orden_actual)))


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


def menu_reclutar(p):
    opciones = []
    for conf in roles_disponibles():
        rol = str(conf["id"])
        coste = _coste_reclutar(rol)
        opciones.append((tr("Contratar: {rol} ({euros})").format(rol=tr(str(conf.get("nombre") or rol)), euros=f"{coste} €"),
                         (lambda r=rol: reclutar_miembro(p, tr("Ayudante"), r)),
                         tr(str(conf.get("ayuda") or "Contrata un ayudante para la expedición."))))
    return _abrir_menu_exp(p, tr("Reclutar para la expedición"), opciones)


def menu_equipo(p):
    """Menú accesible de gestión del equipo de expedición."""
    est = _est(p)
    opciones = [
        (tr("Reclutar especialista"),
         lambda: menu_reclutar(p),
         tr("Contrata ayudantes según su rol, con su coste y parte del botín.")),
    ]
    if getattr(p.j, "banda_gente", None):
        opciones.append((tr("Integrar gente de la banda"),
                         lambda: next((integrar_gente_banda(p, i) for i, g in enumerate(p.j.banda_gente)
                                       if isinstance(g, dict) and not g.get("en_expedicion")), False),
                         tr("Suma a un miembro de tu banda a la expedición como guardaespaldas.")))
    if getattr(p.j, "perro", ""):
        opciones.append((tr("Llevar al perro"),
                         lambda: incorporar_perro(p),
                         tr("Tu perro explora y rastrea; no cobra sueldo ni parte del botín.")))
    for conf in ordenes_disponibles():
        ident = str(conf["id"])
        opciones.append((tr("Dar orden: {orden}").format(orden=tr(str(conf.get("nombre") or ident))),
                         (lambda o=ident: dar_orden(p, o)),
                         tr(str(conf.get("ayuda") or "Cambia la orden táctica del equipo."))))
    opciones.extend([
        (tr("Consumir ración ({r} disp.)").format(r=est.raciones),
         lambda: consumir_racion(p),
         tr("Consume una ración para mantener la moral y la resistencia del equipo.")),
        (tr("Comprar ración ({euros})").format(euros=f"{AJ.entero('precio_racion')} €"),
         lambda: comprar_racion(p),
         tr("Compra una ración de campaña al precio vigente.")),
        (tr("Comprar botiquín ({euros})").format(euros=f"{_entero((SUMINISTROS.get('botiquin') or {}).get('precio', 0))} €"),
         lambda: comprar_suministro(p, "botiquin"),
         tr("Compra un botiquín para curar a un miembro herido.")),
        (tr("Usar botiquín ({n} disp.)").format(n=int((est.suministros or {}).get("botiquin", 0) or 0)),
         lambda: usar_suministro(p, "botiquin"),
         tr("Cura a un miembro herido de la expedición.")),
        (tr("Avanzar un día de expedición"),
         lambda: avanzar_dia(p),
         tr("Consume raciones y paga la nómina diaria; aplica la moral de la orden vigente.")),
    ])
    if len(est.miembros):
        for m in list(est.miembros):
            opciones.append((tr("Despedir a {nombre}").format(nombre=m.get("nombre", "?")),
                             (lambda mid=m.get("id"): despedir_miembro(p, mid)),
                             tr("Rol: {rol}. Moral: {moral}. Parte del botín: {parte}%.").format(
                                 rol=tr(str((ROLES.get(str(m.get("rol"))) or {}).get("nombre") or m.get("rol", ""))),
                                 moral=m.get("moral", 0), parte=m.get("parte_pct", 0))))
    return _abrir_menu_exp(p, tr("Equipo y logística de expedición ({n})").format(n=len(est.miembros)), opciones)


@registrar
class ExpedicionEquipo(Subsistema):
    nombre = "expedicion_equipo"

    def si(self):
        return bool(self.p.cfg["expedicion_equipo"]) and contenido.permite(self.p, "expedicion_equipo")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        ident = str(getattr(l, "id", "") or "").lower()
        if tipo not in ("cementerio", "ruinas", "descampado", "bar", "monumento") and ident not in ("cementerio", "cripta", "museo", "ruinas"):
            return []
        return [Opcion(tr("Equipo y logística de expedición"), lambda: menu_equipo(p),
                       ayuda=tr("Roles del equipo, salarios, carga, moral, raciones y órdenes de campo."))]