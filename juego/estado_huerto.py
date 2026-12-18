"""j.huerto (huerto.py): los bancales, los árboles frutales y la cosecha guardada de la granja."""
from .subsistemas import Estado


class EstadoHuerto(Estado):
    """Lo que se guarda del huerto de la granja y el invernadero."""
    CAMPOS = (
        ("invernadero", "hu_invernadero", False),     # si hay invernadero montado en la granja
        ("bancales", "hu_bancales", 0),               # bancales comprados además de los del invernadero
        ("maquinaria", "hu_maquinaria", 0),           # mejoras de maquinaria: menos agua y menos horas
        ("jornalero", "hu_jornalero", False),         # jornalero que riega cada mañana por un jornal
        ("camas", "hu_camas", []),                    # [{"cultivo": id, "siembra": día, "salud": 100.0, "agua": 100.0}]
        ("arboles", "hu_arboles", []),                # [{"especie": id, "plantado": día, "ultima": día}]
        ("cosecha", "hu_cosecha", {}),                # {producto: kilos} guardados para vender
        ("stats", "hu_stats", {"cosechas": 0, "kilos": 0, "arboles": 0, "ventas": 0}),
    )