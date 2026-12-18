"""j.sanidad_cultivos (sanidad_cultivos.py): fertilidad, rotaciones, plaga y tratamientos."""
from .subsistemas import Estado


class EstadoSanidadCultivos(Estado):
    """Lo que se guarda del suelo, los cultivos y las plagas."""
    CAMPOS = (
        ("fertilidad", "sc_fertilidad", 60),          # fertilidad del suelo (0..100)
        ("ultimo_cultivo", "sc_ultimo_cultivo", ""),  # id del último cultivo sembrado
        ("plaga", "sc_plaga", 0),                     # 0 sin plaga, 1 plaga activa
        ("plagas_curadas", "sc_plagas_curadas", 0),   # plagas curadas
        ("tratamientos", "sc_tratamientos", 0),       # tratamientos aplicados
        ("rotaciones", "sc_rotaciones", 0),           # cambios de cultivo que han rotado bien
        ("abono_verde", "sc_abono_verde", 0),         # abonos verdes sembrados
        ("analisis", "sc_analisis", 0),               # análisis de suelo hechos
        ("subvenciones", "sc_subvenciones", 0),       # ayudas de buenas prácticas cobradas
        ("ultima", "sc_ultima", {}),                  # {actividad: día} de la última vez
    )