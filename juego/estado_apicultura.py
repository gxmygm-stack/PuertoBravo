"""j.apicultura (apicultura.py): las colmenas de la granja, la miel, la cera, lo elaborado y la varroa.

Las claves del guardado llevan el prefijo ap_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoApicultura(Estado):
    """Lo que se guarda de la apicultura."""
    CAMPOS = (("colmenas", "ap_colmenas", 0),          # colmenas montadas en la granja
              ("ultima", "ap_ultima", -1),             # el día de la última cosecha
              ("miel", "ap_miel", 0.0),                # kilos de miel sin vender
              ("cera", "ap_cera", 0.0),                # kilos de cera sin vender
              ("productos", "ap_productos", {}),       # {id de receta: unidades sin vender}
              ("enfermas", "ap_enfermas", False),      # las colmenas tienen varroa
              ("stats", "ap_stats", {}))               # lo montado, cosechado, elaborado y vendido