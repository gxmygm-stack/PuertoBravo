"""j.expedicion_equipo: miembros de expedición, roles, moral, carga, raciones y órdenes de campo."""
from .subsistemas import Estado


class EstadoExpedicionEquipo(Estado):
    CAMPOS = (("miembros", "ee_miembros", []),
              ("raciones", "ee_raciones", 5),
              ("carga_actual", "ee_carga_actual", 0),
              ("orden_actual", "ee_orden_actual", "escoltar"),
              ("moral_media", "ee_moral_media", 80),
              ("stats", "ee_stats", {}))
