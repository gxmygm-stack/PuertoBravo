"""j.despiece_ganado: cortes de despiece, sebo, biogás, heno y ensilaje (despiece_ganado.py)."""
from .subsistemas import Estado


class EstadoDespieceGanado(Estado):
    CAMPOS = (("cortes", "dg_cortes", {}),
              ("sebo", "dg_sebo", 0),
              ("jabon_sebo", "dg_jabon_sebo", 0),
              ("biogas", "dg_biogas", 0),
              ("heno", "dg_heno", 0),
              ("ensilaje", "dg_ensilaje", 0),
              ("forraje_usado", "dg_forraje_usado", 0),
              ("stats", "dg_stats", {}))
