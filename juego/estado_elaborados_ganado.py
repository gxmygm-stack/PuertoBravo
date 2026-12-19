"""j.elaborados_ganado (elaborados_ganado.py): lo que sale de la leche, la carne, la lana, los despojos o el estiércol.

Las claves del guardado llevan el prefijo eg_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoElaboradosGanado(Estado):
    """Lo que se guarda de los elaborados del ganado."""
    CAMPOS = (("productos", "eg_productos", {}),      # {receta: unidades listas para vender}
              ("stats", "eg_stats", {}))              # lo elaborado, vendido y convertido en pienso