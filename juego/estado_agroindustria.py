"""j.agroindustria (agroindustria.py): el obrador, el puesto de mercado y lo que se ha vendido."""
from .subsistemas import Estado


class EstadoAgroindustria(Estado):
    """Lo que se guarda de la agroindustria del campo."""
    CAMPOS = (
        ("crudo", "ai_crudo", {}),                    # {trigo, aceituna, uva, fruta, leche}: kilos en el almacén
        ("producto", "ai_producto", {}),              # {harina, aceite, vino, mermelada, queso, mantequilla}: unidades
        ("obrador", "ai_obrador", 0),                 # nivel 0..3 del obrador (más producción por lote)
        ("puesto", "ai_puesto", 0),                   # nivel 0..3 del puesto de mercado (más demanda y mejor precio)
        ("vendido_hoy", "ai_vendido_hoy", 0),         # unidades vendidas hoy en el puesto
        ("ultimo_dia", "ai_ultimo_dia", -999),        # día en que se abrió el puesto por última vez
        ("total_ventas", "ai_total_ventas", 0),       # unidades vendidas en total
        ("elaboraciones", "ai_elaboraciones", 0),     # lotes elaborados en total
    )