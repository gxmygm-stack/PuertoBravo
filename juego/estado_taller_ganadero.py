"""j.taller_ganadero: curtidos, plumas, tejidos y sus ventas (taller_ganadero.py)."""
from .subsistemas import Estado


class EstadoTallerGanadero(Estado):
    CAMPOS = (("cueros", "tg_cueros", 0),            # pieles curtidas
              ("plumas", "tg_plumas", 0),             # plumas recogidas
              ("tejidos", "tg_tejidos", 0),           # madejas de lana tejidas
              ("ultima_pluma", "tg_ultima_pluma", -1),
              ("stats", "tg_stats", {}))
