"""j.vida_rural_extra: lotes de comida, sobras/compost, dieta y peso, agroturismo/catas y banda ancha rural."""
from .subsistemas import Estado


class EstadoVidaRuralExtra(Estado):
    CAMPOS = (("lotes_comida", "vre_lotes_comida", 0),
              ("sobras", "vre_sobras", 0),
              ("compost_domestico", "vre_compost_domestico", 0),
              ("indice_peso", "vre_indice_peso", 70.0),
              ("riesgo_cronica", "vre_riesgo_cronica", 10),
              ("energia_dieta", "vre_energia_dieta", 0),
              ("catas_hechas", "vre_catas_hechas", 0),
              ("banda_ancha", "vre_banda_ancha", False),
              ("incidentes_privados", "vre_incidentes_privados", 0),
              ("stats", "vre_stats", {}))
