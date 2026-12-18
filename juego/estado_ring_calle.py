"""j.ring_calle (ring_calle.py): las peleas clandestinas, las pistas y las denuncias."""
from .subsistemas import Estado


class EstadoRingCalle(Estado):
    """Lo que se guarda del ring clandestino: última pelea, última investigación, pistas y cuentas."""
    CAMPOS = (("stats", "rc_stats", {}),                # ganadas, perdidas, denuncias, pistas
              ("ultimo", "rc_ultimo", -1),              # día de la última pelea
              ("ultima_investigacion", "rc_inv", -1),   # día de la última investigación
              ("pistas", "rc_pistas", 0))               # pistas acumuladas para denunciar