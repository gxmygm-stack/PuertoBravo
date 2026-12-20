"""Equipo de expedición y logística: roles, salarios, moral, carga, órdenes y suministros de campo.

- Seis roles genéricos: lider, reconocimiento, combate, mecanismos, medico y carga.
- Gestiona reclutamiento, reparto salarial, moral/lealtad, capacidad de carga combinada, órdenes
  de campo (esperar, explorar, escoltar, cargar, retirar) y consumo de raciones de campamento.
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
}, {
    "frases_reclutar": ["Reclutas a {nombre} con el rol de {rol} (salario {euros})."],
    "frases_orden": ["El equipo pasa a la orden: {orden}."],
    "frases_raciones": ["Consumes 1 ración de campamento. Raciones restantes: {r}."],
    "frases_sin_raciones": ["No quedan raciones: baja la moral del equipo."],
    "frases_sobrecarga": ["Sobrecarga detectada ({c}/{max} kg). Asigna un porteador o descarga piezas."],
})

ROLES = ("lider", "reconocimiento", "combate", "mecanismos", "medico", "carga")
ORDENES = ("esperar", "explorar", "escoltar", "cargar", "retirar")


def _est(p):
    return p.j.expedicion_equipo


def capacidad_carga(p):
    """Calcula la carga máxima según el equipo y los porteadores."""
    est = _est(p)
    total = 20
    for m in est.miembros:
        total += AJ.entero("carga_base_miembro")
        if m.get("rol") == "carga":
            total += AJ.entero("carga_extra_porteador")
    return total


def reclutar_miembro(p, nombre, rol="reconocimiento", parte_pct=10):
    """Añade un miembro con cualquier rol (de serie o definido por un mod)."""
    if not str(rol or "").strip():
        return False
    coste = AJ.entero("salario_base")
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est = _est(p)
    miembros = list(est.miembros)
    miembros.append({"nombre": str(nombre), "rol": rol, "moral": 80, "parte_pct": max(0, int(parte_pct))})
    est.miembros = miembros
    p.decir(tr(AJ.frase("frases_reclutar", nombre=nombre, rol=tr(rol), euros=f"{coste} €")))
    return True


def dar_orden(p, orden="escoltar"):
    """Fija la orden táctica vigente (de serie o definida por un mod)."""
    if not str(orden or "").strip():
        return False
    _est(p).orden_actual = orden
    p.decir(tr(AJ.frase("frases_orden", orden=tr(orden))))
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


def consumir_racion(p):
    """Consume una ración; si faltan, penaliza la moral."""
    est = _est(p)
    if int(est.raciones) > 0:
        est.raciones = int(est.raciones) - 1
        p.decir(tr(AJ.frase("frases_raciones", r=est.raciones)))
        return True
    est.moral_media = max(0, int(est.moral_media) - 10)
    p.decir(tr(AJ.frase("frases_sin_raciones")))
    return False


def reparto_neto(p, botin_total):
    """Calcula cuánto queda tras repartir la parte acordada al equipo."""
    pct = sum(int(m.get("parte_pct", 0)) for m in _est(p).miembros)
    pct = min(80, max(0, pct))
    return int(round(max(0, botin_total) * (100 - pct) / 100.0))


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


def menu_equipo(p):
    """Menú accesible de gestión del equipo de expedición."""
    est = _est(p)
    return _abrir_menu_exp(p, tr("Equipo y logística de expedición ({n})").format(n=len(est.miembros)), [
        (tr("Reclutar especialista de reconocimiento"),
         lambda: reclutar_miembro(p, tr("Ayudante"), "reconocimiento", 10),
         tr("Contrata un ayudante de reconocimiento con salario y parte del botín.")),
        (tr("Dar orden: explorar"),
         lambda: dar_orden(p, "explorar"),
         tr("Ordena al equipo explorar la zona y buscar recursos.")),
        (tr("Dar orden: retirar"),
         lambda: dar_orden(p, "retirar"),
         tr("Ordena al equipo replegarse y asegurar la ruta de salida.")),
        (tr("Consumir ración ({r} disp.)").format(r=est.raciones),
         lambda: consumir_racion(p),
         tr("Consume una ración para mantener la moral y la resistencia del equipo.")),
    ])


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
        if tipo not in ("cementerio", "ruinas", "descampado", "bar"):
            return []
        return [Opcion(tr("Equipo y logística de expedición"), lambda: menu_equipo(p),
                       ayuda=tr("Roles del equipo, salarios, carga, moral, raciones y órdenes de campo."))]
