"""j.furtivismo (furtivismo.py): piezas, carne, medicamentos y beneficio del mercado negro rural."""
from .subsistemas import Estado


class EstadoFurtivismo(Estado):
    """Lo que se guarda de la caza furtiva y el mercado negro del campo."""
    CAMPOS = (
        ("furtivos", "fu_furtivos", 0),               # cacerías furtivas con éxito
        ("piezas", "fu_piezas", 0),                    # trofeos y órganos sin vender
        ("mataderos", "fu_mataderos", 0),              # degüellos clandestinos
        ("carne", "fu_carne", 0),                      # unidades de carne de dudosa procedencia
        ("carne_vendida", "fu_carne_vendida", 0),      # unidades de carne vendidas
        ("medicamentos", "fu_medicamentos", 0),        # lotes de medicamentos ilegales colocados
        ("beneficio", "fu_beneficio", 0),              # euros del mercado negro
        ("ultima", "fu_ultima", {}),                   # {actividad: día} de la última vez
    )