"""j.caza_fauna (caza_fauna.py): perro, caballo, rebaño, jefes cazados y trofeos."""
from .subsistemas import Estado


class EstadoCazaFauna(Estado):
    """Lo que se guarda de la caza mayor, el pastoreo y la jauría."""
    CAMPOS = (
        ("perro", "cf_perro", False),                 # perro de caza comprado
        ("caballo", "cf_caballo", False),             # caballo de monte comprado
        ("rebanio", "cf_rebanio", 0),                 # ovejas del rebaño
        ("pastoreos", "cf_pastoreos", 0),             # días de pastoreo con suerte
        ("lobos", "cf_lobos", 0),                     # lobos abatidos en batidas
        ("jefes", "cf_jefes", {}),                    # {id: día} de la última cacería de cada jefe
        ("trofeos", "cf_trofeos", {}),                # {id: cantidad} de trofeos sin montar
        ("montados", "cf_montados", 0),               # trofeos montados en casa
        ("fama", "cf_fama", 0),                       # fama de cazador
        ("ultima", "cf_ultima", {}),                  # {actividad: día} de la última vez
    )