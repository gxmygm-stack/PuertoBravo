"""j.inventario_comun: contenedores unificados (bolsa, maletero, almacén, casa, nevera...) y lotes."""
from .subsistemas import Estado


class EstadoInventarioComun(Estado):
    CAMPOS = (("contenedores", "ic_contenedores", {}),
              ("stats", "ic_stats", {}))
