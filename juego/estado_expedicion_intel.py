"""j.expedicion_intel: rumores, fragmentos de mapa, permisos, facciones rivales y ganchos de serie."""
from .subsistemas import Estado


class EstadoExpedicionIntel(Estado):
    CAMPOS = (("rumores", "ei_rumores", []),
              ("fragmentos_mapa", "ei_fragmentos_mapa", 0),
              ("sitios_descubiertos", "ei_sitios_descubiertos", []),
              ("permiso_arqueo", "ei_permiso_arqueo", False),
              ("progreso_rival", "ei_progreso_rival", 0),
              ("reputacion_facciones", "ei_reputacion_facciones", {}),
              ("capitulo_serie", "ei_capitulo_serie", 1),
              ("stats", "ei_stats", {}))
