"""j.campo_vida (campo_vida.py): casa rural, perro pastor, fama y prestigio de cooperativa."""
from .subsistemas import Estado


class EstadoCampoVida(Estado):
    """Lo que se guarda de la vida rural y la comunidad del campo."""
    CAMPOS = (
        ("perro_pastor", "cv_perro_pastor", False),   # perro pastor comprado
        ("casa_rural", "cv_casa_rural", 0),           # nivel 0..3 de la casa rural (agroturismo)
        ("fama", "cv_fama", 0),                       # fama en la comarca
        ("coop_fama", "cv_coop_fama", 0),             # prestigio en la cooperativa (0..100)
        ("rescates", "cv_rescates", 0),               # animales salvajes rescatados
        ("fiestas", "cv_fiestas", 0),                 # fiestas del pueblo organizadas
        ("ayudas", "cv_ayudas", 0),                   # ayudas de comida tras catástrofes
        ("concursos", "cv_concursos", 0),             # concursos agropecuarios ganados
        ("ultima", "cv_ultima", {}),                  # {actividad: día} de la última vez
    )