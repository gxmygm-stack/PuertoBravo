"""j.registro_productos (registro_productos.py): el registro unificado de productos, su calidad y su trazabilidad.

Las claves del guardado llevan el prefijo rp_ para no chocar con las de otras mecánicas."""
from .subsistemas import Estado


class EstadoRegistroProductos(Estado):
    """Lo que se guarda del registro de productos."""
    CAMPOS = (("calidades", "rp_calidades", {}),     # {"origen:id": "normal"|"buena"|"excelente"}
              ("consumos", "rp_consumos", []),       # últimos consumos: [{"dia", "id", "cantidad", "origen"}]
              ("stats", "rp_stats", {}))             # totales por origen y calidad
