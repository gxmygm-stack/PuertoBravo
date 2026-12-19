"""j.salud_rural: riesgos laborales del campo, vacunación, inspección sanitaria y retirada veterinaria."""
from .subsistemas import Estado


class EstadoSaludRural(Estado):
    CAMPOS = (("riesgo_activo", "sr_riesgo_activo", ""),
              ("vacunas_dias", "sr_vacunas_dias", {}),
              ("retirada_vet_dias", "sr_retirada_vet_dias", 0),
              ("rondas_sanitarias", "sr_rondas_sanitarias", 0),
              ("campanas_salud", "sr_campanas_salud", 0),
              ("alertas_sanitarias", "sr_alertas_sanitarias", 0),
              ("stats", "sr_stats", {}))
