"""j.mundo_eventos_facciones: eventos globales multifase y grafo abierto de reputación entre facciones."""
from .subsistemas import Estado


class EstadoMundoEventosFacciones(Estado):
    CAMPOS = (("eventos_activos", "mef_eventos_activos", {}),
              ("reputacion", "mef_reputacion", {}),
              ("stats", "mef_stats", {}))
