"""Cadena de frío, transporte refrigerado, inspección sanitaria, certificación orgánica y origen.

- Permite contratar/instalar transporte refrigerado para reducir merma en productos perecederos.
- Permite pasar la inspección sanitaria y emitir lotes con código de trazabilidad (origen y fecha).
- Permite obtener certificación orgánica y denominación de origen con prima legal auditada.
- Números y frases en evolucion.json (sección «certificacion_frio») y esquema en editor/esquema_certificacion_frio.py.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("certificacion_frio", {
    "precio_transporte_frio": 320,
    "precio_inspeccion": 50,
    "precio_cert_organica": 260,
    "precio_do": 220,
    "merma_sin_frio_pct": 18,
    "merma_con_frio_pct": 3,
    "prima_lote_certificado": 95,
}, {
    "frases_frio": ["Activas el transporte refrigerado de la granja: la merma de perecederos cae al {pct}%."],
    "frases_inspeccion": ["Superas la inspección sanitaria y recibes el sello de aptitud para venta directa."],
    "frases_organica": ["Obtienes la certificación orgánica oficial para tus productos."],
    "frases_do": ["Obtienes la denominación de origen comarcal."],
    "frases_lote": ["Registras el lote trazable {codigo} ({producto}) y cobras una prima de calidad de {euros}."],
    "frases_sin_inspeccion": ["Antes de emitir lotes certificados necesitas superar la inspección sanitaria."],
})


def _est(p):
    return p.j.certificacion_frio


def activar_transporte_frio(p):
    """Activa la logística de cadena de frío."""
    est = _est(p)
    coste = AJ.entero("precio_transporte_frio")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.transporte_frio or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.transporte_frio = True
    p.decir(tr(AJ.frase("frases_frio", pct=AJ.entero("merma_con_frio_pct"))))
    return True


def calcular_merma(p, cantidad):
    """Calcula la pérdida de transporte según si hay cadena de frío."""
    pct = AJ("merma_con_frio_pct") if _est(p).transporte_frio else AJ("merma_sin_frio_pct")
    return max(0, int(round(max(0, cantidad) * (pct / 100.0))))


def pasar_inspeccion(p):
    """Ejecuta una inspección sanitaria oficial."""
    coste = AJ.entero("precio_inspeccion")
    dinero = int(getattr(p.j, "dinero", 0))
    if dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est = _est(p)
    est.inspecciones_ok = int(est.inspecciones_ok) + 1
    p.decir(tr(AJ.frase("frases_inspeccion")))
    return True


def certificar_organico(p):
    """Obtiene la certificación orgánica oficial."""
    est = _est(p)
    coste = AJ.entero("precio_cert_organica")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.certificacion_organica or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.certificacion_organica = True
    p.decir(tr(AJ.frase("frases_organica")))
    return True


def certificar_origen(p):
    """Obtiene la denominación de origen."""
    est = _est(p)
    coste = AJ.entero("precio_do")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.denominacion_origen or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.denominacion_origen = True
    p.decir(tr(AJ.frase("frases_do")))
    return True


def emitir_lote_trazable(p, producto="aceite"):
    """Registra un lote trazable y liquida prima legal si hay inspección vigente."""
    est = _est(p)
    if int(est.inspecciones_ok) <= 0:
        p.decir(tr(AJ.frase("frases_sin_inspeccion")))
        return ""
    lotes = list(est.lotes_trazables)
    codigo = f"PB-{len(lotes) + 1:04d}"
    lotes.append({"codigo": codigo, "producto": str(producto), "organico": bool(est.certificacion_organica), "origen": bool(est.denominacion_origen)})
    est.lotes_trazables = lotes
    prima = AJ.entero("prima_lote_certificado")
    if est.certificacion_organica:
        prima += 25
    if est.denominacion_origen:
        prima += 20
    if hasattr(p, "ingresar"):
        p.ingresar(prima, tr("Prima de trazabilidad y certificación"), "certificacion_frio")
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + prima
    p.decir(tr(AJ.frase("frases_lote", codigo=codigo, producto=str(producto), euros=f"{prima} €")))
    return codigo


def menu_certificacion_frio(p):
    """Menú accesible de cadena de frío, inspección y certificaciones."""
    while True:
        est = _est(p)
        m = Menu(tr("Cadena de frío, inspección y certificación"), [
            Opcion("1", tr("Activar transporte refrigerado ({e})").format(e=tr("activo") if est.transporte_frio else tr("no"))),
            Opcion("2", tr("Pasar inspección sanitaria ({n} aprobadas)").format(n=int(est.inspecciones_ok))),
            Opcion("3", tr("Obtener certificación orgánica")),
            Opcion("4", tr("Obtener denominación de origen")),
            Opcion("5", tr("Emitir lote trazable certificado")),
            Opcion("0", tr("Volver")),
        ])
        el = p.elegir(m)
        if el == "1":
            activar_transporte_frio(p)
        elif el == "2":
            pasar_inspeccion(p)
        elif el == "3":
            certificar_organico(p)
        elif el == "4":
            certificar_origen(p)
        elif el == "5":
            emitir_lote_trazable(p, "cosecha")
        else:
            break


@registrar
class CertificacionFrio(Subsistema):
    nombre = "certificacion_frio"

    def activo(self, p):
        return bool(contenido.disponible(p, "certificacion_frio")) and bool(getattr(p.cfg, "certificacion_frio", True))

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
        return [Opcion(tr("Cadena de frío y certificaciones"), lambda: menu_certificacion_frio(p),
                       ayuda=tr("Transporte refrigerado, inspección sanitaria, sello orgánico, origen y lotes trazables."))]
