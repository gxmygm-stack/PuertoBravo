"""Vida rural doméstica: preparación por lotes, sobras a compost, dieta/peso, agroturismo y banda ancha.

- Cocina doméstica avanzada: preparación de comidas por lotes (lote_comida), gestión de sobras con
  compostaje doméstico y seguimiento del efecto de la dieta sobre peso, riesgo crónico y energía.
- Dinamización rural legal: agroturismo y jornadas de cata (ingreso auditado) y banda ancha rural.
- Los incidentes sanitarios irregulares (medicamento falso, veterinaria deficiente, abuso de antibióticos
  y ocultación de brote) quedan estrictamente aislados fuera de línea (contenido_en_linea: private).
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("vida_rural_extra", {
    "raciones_lote": 4,
    "pago_agroturismo": 85,
    "precio_banda_ancha": 90,
    "calor_incidente": 15,
    "horas_lote": 1.5,
    "horas_cata": 2,
}, {
    "frases_lote": ["Preparas un lote casero de {n} raciones para la semana y aprovechas los ingredientes."],
    "frases_sobras": ["Llevas {n} raciones de sobras al compostador doméstico. Compost acumulado: {c}."],
    "frases_sin_sobras": ["No hay sobras pendientes para compostar."],
    "frases_dieta": ["Dieta {tipo}: índice de peso {peso}, riesgo crónico {riesgo}%, ajuste de energía {ener}."],
    "frases_cata": ["Organizas una jornada de agroturismo y cata de productos locales. Cobras {euros}."],
    "frases_banda_ancha": ["Instalas banda ancha rural en la finca por {euros}."],
    "frases_incidente_privado": ["Incidente fuera de línea ({tipo}): sube el calor y baja la confianza sanitaria."],
})

INCIDENTES_PRIVADOS = (
    "medicamento_falso",
    "vet_deficiente",
    "abuso_antibiotico",
    "ocultar_brote",
)


def _est(p):
    return p.j.vida_rural_extra


def preparar_lote_comida(p, raciones=None):
    """Prepara comida por lotes y genera una pequeña cantidad de sobras compostables."""
    est = _est(p)
    n = max(1, int(AJ.entero("raciones_lote") if raciones is None else raciones))
    est.lotes_comida = int(est.lotes_comida) + n
    est.sobras = int(est.sobras) + max(1, n // 4)
    p.avanzar_horas(AJ("horas_lote"))
    p.decir(tr(AJ.frase("frases_lote", n=n)))
    return n


def reciclar_sobras_compost(p):
    """Convierte sobras domésticas en compost para el huerto."""
    est = _est(p)
    n = int(est.sobras)
    if n <= 0:
        p.decir(tr(AJ.frase("frases_sin_sobras")))
        return 0
    est.sobras = 0
    est.compost_domestico = int(est.compost_domestico) + n
    p.decir(tr(AJ.frase("frases_sobras", n=n, c=int(est.compost_domestico))))
    return n


def registrar_dieta(p, tipo="equilibrada"):
    """Ajusta peso, riesgo de enfermedad crónica y energía según la dieta."""
    est = _est(p)
    if tipo == "pesada":
        est.indice_peso = round(float(est.indice_peso) + 0.6, 1)
        est.riesgo_cronica = min(100, int(est.riesgo_cronica) + 4)
        est.energia_dieta = -5
    elif tipo == "ligera":
        est.indice_peso = round(max(45.0, float(est.indice_peso) - 0.5), 1)
        est.riesgo_cronica = max(0, int(est.riesgo_cronica) - 3)
        est.energia_dieta = 5
    else:
        tipo = "equilibrada"
        est.riesgo_cronica = max(0, int(est.riesgo_cronica) - 2)
        est.energia_dieta = 8
    p.decir(tr(AJ.frase("frases_dieta", tipo=tr(tipo), peso=est.indice_peso, riesgo=est.riesgo_cronica, ener=est.energia_dieta)))
    return est.energia_dieta


def organizar_agroturismo(p):
    """Organiza una cata / jornada de agroturismo con ingreso auditado."""
    est = _est(p)
    pago = AJ.entero("pago_agroturismo")
    est.catas_hechas = int(est.catas_hechas) + 1
    p.avanzar_horas(AJ("horas_cata"))
    if hasattr(p, "ingresar"):
        p.ingresar(pago, tr("Agroturismo y cata rural"), "vida_rural_extra")
    else:
        p.j.dinero = int(getattr(p.j, "dinero", 0)) + pago
    p.decir(tr(AJ.frase("frases_cata", euros=f"{pago} €")))
    return pago


def contratar_banda_ancha(p):
    """Instala conectividad de banda ancha rural."""
    est = _est(p)
    coste = AJ.entero("precio_banda_ancha")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.banda_ancha or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.banda_ancha = True
    p.decir(tr(AJ.frase("frases_banda_ancha", euros=f"{coste} €")))
    return True


def registrar_incidente_privado(p, tipo="medicamento_falso"):
    """Solo fuera de línea (aislado): simula fraude sanitario y sube la vigilancia."""
    if getattr(p, "en_linea", False) or tipo not in INCIDENTES_PRIVADOS:
        return False
    est = _est(p)
    est.incidentes_privados = int(est.incidentes_privados) + 1
    p.j.calor = int(getattr(p.j, "calor", 0)) + AJ.entero("calor_incidente")
    p.decir(tr(AJ.frase("frases_incidente_privado", tipo=tr(tipo))))
    return True


def menu_vida_rural_extra(p):
    """Menú accesible de vida rural doméstica, agroturismo y conectividad."""
    while True:
        est = _est(p)
        m = Menu(tr("Vida rural, cocina y agroturismo"), [
            Opcion("1", tr("Preparar lote de comida ({n} disp.)").format(n=int(est.lotes_comida))),
            Opcion("2", tr("Compostar sobras ({s} pendientes)").format(s=int(est.sobras))),
            Opcion("3", tr("Registrar comida equilibrada")),
            Opcion("4", tr("Organizar agroturismo y cata local")),
            Opcion("5", tr("Contratar banda ancha rural")),
            Opcion("0", tr("Volver")),
        ])
        el = p.elegir(m)
        if el == "1":
            preparar_lote_comida(p)
        elif el == "2":
            reciclar_sobras_compost(p)
        elif el == "3":
            registrar_dieta(p, "equilibrada")
        elif el == "4":
            organizar_agroturismo(p)
        elif el == "5":
            contratar_banda_ancha(p)
        else:
            break


@registrar
class VidaRuralExtra(Subsistema):
    nombre = "vida_rural_extra"

    def activo(self, p):
        return bool(contenido.disponible(p, "vida_rural_extra")) and bool(getattr(p.cfg, "vida_rural_extra", True))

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
        return [Opcion(tr("Vida rural, cocina y agroturismo"), lambda: menu_vida_rural_extra(p),
                       ayuda=tr("Lotes de comida, sobras a compost, dieta, catas de agroturismo y banda ancha rural."))]
