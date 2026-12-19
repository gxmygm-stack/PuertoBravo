"""j.farmacia_clinica (farmacia_clinica.py): botiquín con receta, caducidad, dosis, efectos e interacciones.

Las claves del guardado llevan el prefijo fc_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoFarmaciaClinica(Estado):
    """Lo que se guarda del botiquín y su historial."""
    CAMPOS = (("medicinas", "fc_medicinas", {}),      # {id: {"n": unidades, "caduca": día}}
              ("ultima", "fc_ultima", {}),            # {"id": medicamento, "dia": día}
              ("efectos", "fc_efectos", []),          # [{"id": efecto, "hasta": día}]
              ("stats", "fc_stats", {}))              # compras, tomas, caducadas e interacciones
