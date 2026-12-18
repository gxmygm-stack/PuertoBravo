"""j.campo_crimen (campo_crimen.py): lo que se ha hecho y las esperas de cada delito del campo."""
from .subsistemas import Estado


class EstadoCampoCrimen(Estado):
    """Lo que se guarda de los delitos del campo y la agroeconomía sucia."""
    CAMPOS = (
        ("proteccion", "cc_proteccion", 0),          # cobros de protección
        ("sabotajes", "cc_sabotajes", 0),            # riegos saboteados
        ("venenos", "cc_venenos", 0),                # piensos envenenados
        ("incendios", "cc_incendios", 0),            # almacenes quemados
        ("seguros", "cc_seguros", 0),                # fraudes al seguro
        ("sobornos", "cc_sobornos", 0),              # inspectores sobornados
        ("subvenciones", "cc_subvenciones", 0),      # subvenciones fraudulentas
        ("aguas", "cc_aguas", 0),                    # robos de agua
        ("quimicos", "cc_quimicos", 0),              # cosechas con químico prohibido
        ("lavados", "cc_lavados", 0),                # lavados de dinero
        ("tierras", "cc_tierras", 0),                # tierras ocupadas
        ("sucio", "cc_sucio", 0),                    # euros negros que han pasado por tus manos
        ("protegido_hasta", "cc_protegido_hasta", -1),  # día hasta el que el inspector mira para otro lado
        ("ultima", "cc_ultima", {}),                 # {actividad: día} de la última vez
    )