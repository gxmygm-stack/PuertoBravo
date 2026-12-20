"""j.expedicion_trampas: trampas, mecanismos, equipo con durabilidad y estados de exposición."""
from .subsistemas import Estado


class EstadoExpedicionTrampas(Estado):
    CAMPOS = (("luz_bateria", "et_luz_bateria", 100),
              ("cuerda_usos", "et_cuerda_usos", 3),
              ("palanca_dur", "et_palanca_dur", 5),
              ("mascara_filtro", "et_mascara_filtro", 3),
              ("trampas_desarmadas", "et_trampas_desarmadas", []),
              ("trampas_detectadas", "et_trampas_detectadas", []),
              ("mecanismos_resueltos", "et_mecanismos_resueltos", []),
              ("exposicion", "et_exposicion", ""),
              ("efectos_pendientes", "et_efectos_pendientes", []),
              ("ruido", "et_ruido", 0),
              ("stats", "et_stats", {}))