"""j.expedicion_guardias: encuentros subterráneos, patrullas, jefes por fases y tablas de botín."""
from .subsistemas import Estado


class EstadoExpedicionGuardias(Estado):
    CAMPOS = (("encuentro_activo", "eg_encuentro_activo", ""),
              ("encuentro_prof", "eg_encuentro_prof", 1),
              ("encuentro_sala", "eg_encuentro_sala", ""),
              ("jefe_vida", "eg_jefe_vida", 0),
              ("jefe_max", "eg_jefe_max", 0),
              ("jefe_fase", "eg_jefe_fase", 1),
              ("alerta", "eg_alerta", 0),
              ("guardias_derrotados", "eg_guardias_derrotados", []),
              ("derrotados", "eg_derrotados", 0),
              ("retiradas", "eg_retiradas", 0),
              ("stats", "eg_stats", {}))
