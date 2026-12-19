"""Despiece fino ganadero, aprovechamiento del sebo, biogás agrícola y forrajes propios.

- Permite despiezar carne en cortes (solomillo, jamón fresco, costillas, vísceras) y aprovechar el sebo
  para producir jabón de sebo.
- Permite fermentar estiércol con restos vegetales para obtener biogás, utilizable para venta legal o
  ahorro energético en la granja.
- Permite producir heno y ensilaje propio como alternativa al pienso comprado.
- Opción «Despiece y biogás»: sí o no. En servidor va con la vida diaria (contenido.py).
- Números y frases en evolucion.json (sección «despiece_ganado») y esquema en editor/esquema_despiece_ganado.py.
  Subsistema p.sis.despiece_ganado; estado en j.despiece_ganado (estado_despiece_ganado.py).
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("despiece_ganado", {
    "horas_despiece": 2,
    "horas_sebo": 1.5,
    "horas_biogas": 2,
    "horas_forraje": 2,
    "estiercol_por_biogas": 10,
    "precio_solomillo": 18,
    "precio_jamon_fresco": 11,
    "precio_costillas": 9,
    "precio_visceras": 5,
    "precio_sebo": 4,
    "precio_jabon_sebo": 7,
    "precio_biogas": 12,
    "ahorro_pienso_heno": 2,
    "ahorro_pienso_ensilaje": 3,
}, {
    "frases_despiece": ["Despiezas {kg} kg de carne y obtienes cortes finos y {sebo} kg de sebo."],
    "frases_sin_carne": ["No hay bastante carne en la granja para despiezar."],
    "frases_sebo_jabon": ["Fundes {n} kg de sebo y elaboras {m} pastillas de jabón artesanal."],
    "frases_sin_sebo": ["No tienes suficiente sebo acumulado."],
    "frases_biogas": ["Fermentas estiércol y paja y generas {n} bombonas de biogás."],
    "frases_sin_estiercol": ["Hace falta más estiércol en la granja para cargar el digestor."],
    "frases_forraje": ["Preparas {n} fardos de {tipo} propio para alimentar al ganado."],
    "frases_venta": ["Vendes {detalle} en la cooperativa por {euros}."],
    "frases_sin_stock": ["No tienes existencias de despiece, jabón ni biogás para vender."],
})

CORTES = (
    ("solomillo", 0.15, "precio_solomillo"),
    ("jamon_fresco", 0.30, "precio_jamon_fresco"),
    ("costillas", 0.25, "precio_costillas"),
    ("visceras", 0.15, "precio_visceras"),
)


def _est(p):
    return p.j.despiece_ganado


def _carne_disponible(p):
    g = getattr(p.j, "ganaderia", None)
    if g is None:
        return 0
    return int(getattr(g, "carne", 0) or 0)


def _consumir_carne(p, kg):
    g = getattr(p.j, "ganaderia", None)
    if g is None or int(getattr(g, "carne", 0) or 0) < kg:
        return False
    g.carne = int(g.carne) - kg
    return True


def _estiercol_disponible(p):
    g = getattr(p.j, "ganaderia", None)
    if g is None:
        return 0
    return int(getattr(g, "estiercol", 0) or 0)


def _consumir_estiercol(p, kg):
    g = getattr(p.j, "ganaderia", None)
    if g is None or int(getattr(g, "estiercol", 0) or 0) < kg:
        return False
    g.estiercol = int(g.estiercol) - kg
    return True


def despiezar_carne(p, kg=10):
    """Divide carne en cuatro cortes nobles y sebo aprovechable."""
    kg = max(1, int(kg))
    if not _consumir_carne(p, kg):
        p.decir(tr(AJ.frase("frases_sin_carne")))
        return False
    est = _est(p)
    cortes = dict(est.cortes)
    for nombre, prop, _ in CORTES:
        cortes[nombre] = int(cortes.get(nombre, 0)) + max(1, round(kg * prop))
    sebo_nuevo = max(1, round(kg * 0.15))
    est.cortes = cortes
    est.sebo = int(est.sebo) + sebo_nuevo
    p.avanzar_horas(AJ("horas_despiece"))
    p.decir(tr(AJ.frase("frases_despiece")).format(kg=kg, sebo=sebo_nuevo))
    return True


def elaborar_jabon_sebo(p, kg_sebo=2):
    """Convierte sebo acumulado en jabón artesanal."""
    kg_sebo = max(1, int(kg_sebo))
    est = _est(p)
    if int(est.sebo) < kg_sebo:
        p.decir(tr(AJ.frase("frases_sin_sebo")))
        return False
    est.sebo = int(est.sebo) - kg_sebo
    pastillas = kg_sebo * 2
    est.jabon_sebo = int(est.jabon_sebo) + pastillas
    p.avanzar_horas(AJ("horas_sebo"))
    p.decir(tr(AJ.frase("frases_sebo_jabon")).format(n=kg_sebo, m=pastillas))
    return True


def producir_biogas(p, bombonas=1):
    """Fermenta estiércol para obtener bombonas de biogás."""
    bombonas = max(1, int(bombonas))
    req = AJ.entero("estiercol_por_biogas") * bombonas
    if not _consumir_estiercol(p, req):
        p.decir(tr(AJ.frase("frases_sin_estiercol")))
        return False
    est = _est(p)
    est.biogas = int(est.biogas) + bombonas
    p.avanzar_horas(AJ("horas_biogas"))
    p.decir(tr(AJ.frase("frases_biogas")).format(n=bombonas))
    return True


def preparar_forraje(p, tipo="heno", fardos=3):
    """Produce heno o ensilaje propio para reducir la compra de pienso."""
    tipo = "ensilaje" if tipo == "ensilaje" else "heno"
    fardos = max(1, int(fardos))
    est = _est(p)
    if tipo == "heno":
        est.heno = int(est.heno) + fardos
    else:
        est.ensilaje = int(est.ensilaje) + fardos
    p.avanzar_horas(AJ("horas_forraje"))
    p.decir(tr(AJ.frase("frases_forraje")).format(n=fardos, tipo=tr(tipo)))
    return True


def vender_todo(p):
    """Vende legalmente los cortes, jabón de sebo y biogás sobrante."""
    est = _est(p)
    total = 0
    partes = []
    for nombre, _, clave_precio in CORTES:
        cant = int(est.cortes.get(nombre, 0))
        if cant > 0:
            total += int(round(cant * AJ(clave_precio)))
            partes.append(f"{cant}×{nombre}")
    est.cortes = {}
    if int(est.jabon_sebo) > 0:
        cant = int(est.jabon_sebo)
        total += int(round(cant * AJ("precio_jabon_sebo")))
        partes.append(f"{cant}×jabón")
        est.jabon_sebo = 0
    if int(est.biogas) > 0:
        cant = int(est.biogas)
        total += int(round(cant * AJ("precio_biogas")))
        partes.append(f"{cant}×biogás")
        est.biogas = 0
    if total <= 0:
        p.decir(tr(AJ.frase("frases_sin_stock")))
        return 0
    p.cobrar_o_pagar = getattr(p, "cobrar", None)
    if hasattr(p, "ingresar"):
        p.ingresar(total, tr("Venta de despiece y biogás"), "despiece_ganado")
    else:
        p.j.dinero = getattr(p.j, "dinero", 0) + total
    p.decir(tr(AJ.frase("frases_venta")).format(detalle=", ".join(partes), euros=f"{total} €"))
    return total


def menu_despiece(p):
    """Menú interactivo compatible con teclado, lector de pantalla y CLI."""
    est = _est(p)
    while True:
        opciones = [
            Opcion("1", tr("Despiezar 10 kg de carne ({d} kg disp.)").format(d=_carne_disponible(p))),
            Opcion("2", tr("Elaborar jabón de sebo ({s} kg de sebo)").format(s=int(est.sebo))),
            Opcion("3", tr("Producir biogás ({e} kg de estiércol)").format(e=_estiercol_disponible(p))),
            Opcion("4", tr("Preparar heno propio ({n} fardos)").format(n=int(est.heno))),
            Opcion("5", tr("Preparar ensilaje propio ({n} fardos)").format(n=int(est.ensilaje))),
            Opcion("6", tr("Vender cortes, jabón y biogás en la cooperativa")),
            Opcion("0", tr("Volver")),
        ]
        m = Menu(tr("Despiece, biogás y forrajes"), opciones)
        el = p.elegir(m)
        if el == "1":
            despiezar_carne(p, 10)
        elif el == "2":
            elaborar_jabon_sebo(p, 2)
        elif el == "3":
            producir_biogas(p, 1)
        elif el == "4":
            preparar_forraje(p, "heno", 3)
        elif el == "5":
            preparar_forraje(p, "ensilaje", 3)
        elif el == "6":
            vender_todo(p)
        else:
            break


@registrar
class DespieceGanado(Subsistema):
    nombre = "despiece_ganado"

    def activo(self, p):
        return bool(contenido.disponible(p, "despiece_ganado")) and bool(getattr(p.cfg, "despiece_ganado", True))

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.activo(p) or l is None or not getattr(l, "id", None):
            return []
        try:
            from . import trabajos_mundo as TM
            if TM.campo_de(l) is None:
                return []
        except (ImportError, AttributeError):
            return []
        return [Opcion(tr("Despiece, biogás y forrajes"), lambda: menu_despiece(p),
                       ayuda=tr("Despieza carne, fabrica jabón de sebo, fermenta biogás y prepara forraje propio."))]
