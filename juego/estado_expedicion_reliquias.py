"""j.expedicion_reliquias: inventario de reliquias con tasación, restauración, colección y circulación."""
from .subsistemas import Estado


class EstadoExpedicionReliquias(Estado):
    CAMPOS = (("reliquias", "er_reliquias", []),
              ("coleccion", "er_coleccion", []),
              ("donadas", "er_donadas", 0),
              ("vendidas", "er_vendidas", 0),
              ("investigacion", "er_investigacion", 0),
              ("stats", "er_stats", {}))