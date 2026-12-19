"""j.crimen_rural (crimen_rural.py): cuándo hiciste cada delito del campo y cuánto has sacado en negro.

Las claves del guardado llevan el prefijo cri_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoCrimenRural(Estado):
    """Lo que se guarda de los delitos sucios del campo."""
    CAMPOS = (("ultima", "cri_ultima", {}),       # {id del delito: día en que se hizo}
              ("stats", "cri_stats", {}))         # hechos, pillados y botín negro total