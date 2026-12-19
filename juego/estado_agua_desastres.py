"""j.agua_desastres: derechos de riego, riego por goteo, desastres climáticos (sequía, helada, granizo) y seguro agrario."""
from .subsistemas import Estado


class EstadoAguaDesastres(Estado):
    CAMPOS = (("derecho_agua", "ad_derecho_agua", 100),
              ("agua_disponible", "ad_agua_disponible", 100),
              ("goteo", "ad_goteo", False),
              ("malla_granizo", "ad_malla_granizo", False),
              ("proteccion_helada", "ad_proteccion_helada", False),
              ("seguro_activo", "ad_seguro_activo", False),
              ("desastre_activo", "ad_desastre_activo", ""),
              ("perdida_pct", "ad_perdida_pct", 0),
              ("stats", "ad_stats", {}))
