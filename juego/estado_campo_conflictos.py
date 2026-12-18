"""j.campo_conflictos (campo_conflictos.py): el historial del campo y las esperas de cada actividad."""
from .subsistemas import Estado


class EstadoCampoConflictos(Estado):
    """Lo que se guarda de los conflictos del campo."""
    CAMPOS = (
        ("robos", "ca_robos", 0),                 # robos de ganado con éxito
        ("defensas", "ca_defensas", 0),           # defensas de la granja ganadas
        ("poachers", "ca_poachers", 0),           # redadas contra furtivos
        ("fincas", "ca_fincas", 0),               # fincas tomadas con la banda
        ("fama", "ca_fama", 0),                   # fama de hombre del campo
        ("ultima", "ca_ultima", {}),              # {actividad: día} de la última vez
    )