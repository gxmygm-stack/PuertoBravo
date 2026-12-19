"""j.menu_diario (menu_diario.py): los platos del día que sirves en el bar o restaurante.

Las claves del guardado llevan el prefijo md_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoMenuDiario(Estado):
    """Lo que se guarda del menú diario."""
    CAMPOS = (("dia", "md_dia", -1),              # día del último servicio
              ("vendidos", "md_vendidos", 0),       # raciones servidas hoy
              ("stats", "md_stats", {}))            # totales de platos y euros
