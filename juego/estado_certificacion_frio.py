"""j.certificacion_frio: cadena de frío, transporte refrigerado, inspección sanitaria y certificación orgánica."""
from .subsistemas import Estado


class EstadoCertificacionFrio(Estado):
    CAMPOS = (("transporte_frio", "cf_transporte_frio", False),
              ("certificacion_organica", "cf_certificacion_organica", False),
              ("denominacion_origen", "cf_denominacion_origen", False),
              ("inspecciones_ok", "cf_inspecciones_ok", 0),
              ("lotes_trazables", "cf_lotes_trazables", []),
              ("stats", "cf_stats", {}))
