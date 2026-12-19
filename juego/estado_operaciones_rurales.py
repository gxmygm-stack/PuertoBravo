"""j.operaciones_rurales (operaciones_rurales.py): cuándo hiciste cada operación o emergencia y cuántas salieron bien.

Las claves del guardado llevan el prefijo orur_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoOperacionesRurales(Estado):
    """Lo que se guarda de las operaciones y emergencias del campo."""
    CAMPOS = (("ultima", "orur_ultima", {}),     # {id de la operación: día en que se hizo}
              ("stats", "orur_stats", {}))       # salidas, logros y fallos