"""j.expedicion: progreso persistente de sitios arqueológicos/subterráneos, salas, pisos y botín."""
from .subsistemas import Estado


class EstadoExpedicion(Estado):
    CAMPOS = (("sitio_actual", "ex_sitio_actual", ""),
              ("sala_actual", "ex_sala_actual", ""),
              ("progreso_sitios", "ex_progreso_sitios", {}),
              ("botin_pendiente", "ex_botin_pendiente", []),
              ("turnos_restantes", "ex_turnos_restantes", 0),
              ("stats", "ex_stats", {}))
