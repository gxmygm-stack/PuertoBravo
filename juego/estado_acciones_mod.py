"""j.acciones_mod: contadores y marcas persistentes de acciones declarativas definidas por mods."""
from .subsistemas import Estado


class EstadoAccionesMod(Estado):
    CAMPOS = (("marcas", "am_marcas", {}),
              ("stats", "am_stats", {}))
