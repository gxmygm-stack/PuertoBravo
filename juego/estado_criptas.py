"""j.criptas (criptas.py): las piezas encontradas en las catacumbas y lo que has hecho con ellas."""
from .subsistemas import Estado


class EstadoCriptas(Estado):
    """Lo que se guarda de las catacumbas: las piezas en el zurrón, el último día de incursión y las cuentas."""
    CAMPOS = (("piezas", "cr_piezas", []),        # [{"nombre": ..., "valor": n, "sitio": id}]
              ("ultimo", "cr_ultimo", -1),        # día de la última incursión (una al día)
              ("stats", "cr_stats", {}))          # {"incursiones": n, "vendidas": n, "donadas": n, "valor": n}