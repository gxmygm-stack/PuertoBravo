"""j.herbolaria (herbolaria.py): el jardín medicinal, las hierbas secas y los preparados.

Las claves del guardado llevan el prefijo hb_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoHerbolaria(Estado):
    """Lo que se guarda del jardín medicinal y la herboristería."""
    CAMPOS = (("parcelas", "hb_parcelas", []),        # [{"planta": id, "dias": días que le faltan}]
              ("frescas", "hb_frescas", {}),          # {planta: kilos recién cosechados}
              ("secas", "hb_secas", {}),              # {planta: kilos de hierba seca}
              ("productos", "hb_productos", {}),      # {receta: unidades listas para vender}
              ("caduca", "hb_caduca", {}),            # {receta: día en que caduca la tanda}
              ("stats", "hb_stats", {}))              # lo sembrado, secado, elaborado y vendido