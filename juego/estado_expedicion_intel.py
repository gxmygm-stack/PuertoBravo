"""j.expedicion_intel: rumores, fragmentos de mapa, progreso por sitio, permisos, facciones y capítulos de serie."""
from .subsistemas import Estado


class EstadoExpedicionIntel(Estado):
    CAMPOS = (("rumores", "ei_rumores", []),
              ("fragmentos_mapa", "ei_fragmentos_mapa", 0),
              ("sitios_descubiertos", "ei_sitios_descubiertos", []),
              ("progreso_sitios", "ei_progreso_sitios", {}),
              ("sitios_asegurados", "ei_sitios_asegurados", []),
              ("permiso_arqueo", "ei_permiso_arqueo", False),
              ("progreso_rival", "ei_progreso_rival", 0),
              ("reputacion_facciones", "ei_reputacion_facciones", {}),
              ("capitulo_serie", "ei_capitulo_serie", 1),
              ("capitulos_cobrados", "ei_capitulos_cobrados", []),
              ("stats", "ei_stats", {}))
