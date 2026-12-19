"""Esquema del editor para la farmacia clínica (farmacia_clinica.py)."""
from juego.i18n import tr
from juego import farmacia_clinica
from .esquema_ganaderia import _campos, c, _HORAS

_NUM = {
    "caduca_dias": (tr("Días que aguanta un medicamento en el botiquín"), tr("Días"), 0, 3650),
    "max_dosis": (tr("Dosis máximas por medicamento"), tr("Entero"), 1, 1000),
    "receta_dias": (tr("Días que vale una receta"), tr("Días"), 1, 365),
}
_MED = [
    c("id", tr("Identificador"), req=True),
    c("nombre", tr("Nombre"), req=True, ayuda=tr("Como sale en la farmacia: Paracetamol.")),
    c("enfermedad", tr("Enfermedad que trata"), req=True, ayuda=tr("Identificador de una enfermedad de salud.py.")),
    c("receta", tr("Necesita receta"), "booleano", tr("Sí: solo con receta del médico.")),
    c("precio", tr("Precio"), "entero", tr("En euros."), minimo=0, maximo=10000, defecto=8),
    c("efecto", tr("Efecto secundario"), ayuda=tr("sueño, estómago... Vacío: ninguno.")),
    c("ayuda", tr("Ayuda"), ayuda=tr("Texto que explica para qué sirve.")),
]
ESQUEMAS = {
    "ajuste_farmacia_clinica": {"titulo": tr("Farmacia clínica: números y frases"), "campos": _campos(farmacia_clinica.AJ, _NUM)},
    "medicamento": {"titulo": tr("Medicamento"), "resumen": lambda d: tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?")), "campos": _MED},
}
SECCIONES = [("farmacia_clinica", tr("Farmacia clínica: números y frases"), "ajuste_farmacia_clinica"),
             ("medicamentos", tr("Farmacia clínica: medicamentos"), "medicamento")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "mundo_vida"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
