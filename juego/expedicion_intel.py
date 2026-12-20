"""Inteligencia de sitios, prospección, permisos arqueológicos, facciones rivales y ganchos de serie.

- Gestiona rumores, fragmentos de mapa y descubrimiento de nuevos sitios subterráneos.
- Controla permisos legales de excavación, progreso de equipos rivales y reputación con facciones
  (arqueologia, autoridades, coleccionistas, submundo).
- Expone ganchos de capítulo y final para que mods externos enlacen sus propias cadenas en misiones.
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("expedicion_intel", {
    "fragmentos_para_sitio": 3,
    "precio_permiso": 200,
    "avance_rival_turno": 15,
    "calor_sin_permiso": 8,
}, {
    "frases_rumor": ["Recoges un rumor sobre un sitio subterráneo: «{pista}»."],
    "frases_fragmento": ["Encuentras un fragmento de mapa ({n}/{req})."],
    "frases_descubierto": ["Completas el mapa y localizas un nuevo sitio: «{sitio}»."],
    "frases_permiso": ["Obtienes un permiso legal de prospección por {euros}."],
    "frases_rival": ["Un equipo rival avanza en la zona (progreso rival: {pct}%)."],
    "frases_final": ["Gancho de serie activado: capítulo {cap}, facción dominante «{fac}»."],
})

FACCIONES = ("arqueologia", "autoridades", "coleccionistas", "submundo")


def _est(p):
    return p.j.expedicion_intel


def registrar_rumor(p, pista="cámara antigua al norte"):
    """Añade una pista o rumor al archivo de prospección."""
    est = _est(p)
    lista = list(est.rumores)
    lista.append(str(pista))
    est.rumores = lista
    p.decir(tr(AJ.frase("frases_rumor", pista=pista)))
    return len(lista)


def sumar_fragmento_mapa(p, sitio_id="sitio_nuevo"):
    """Acumula fragmentos de mapa; al completar el umbral descubre el sitio."""
    est = _est(p)
    est.fragmentos_mapa = int(est.fragmentos_mapa) + 1
    req = AJ.entero("fragmentos_para_sitio")
    if est.fragmentos_mapa >= req:
        est.fragmentos_mapa -= req
        desc = list(est.sitios_descubiertos)
        if sitio_id not in desc:
            desc.append(sitio_id)
        est.sitios_descubiertos = desc
        p.decir(tr(AJ.frase("frases_descubierto", sitio=sitio_id)))
        return True
    p.decir(tr(AJ.frase("frases_fragmento", n=est.fragmentos_mapa, req=req)))
    return False


def comprar_permiso_arqueo(p):
    """Adquiere permiso oficial para evitar sanciones en sitios protegidos."""
    est = _est(p)
    coste = AJ.entero("precio_permiso")
    dinero = int(getattr(p.j, "dinero", 0))
    if est.permiso_arqueo or dinero < coste:
        return False
    p.j.dinero = dinero - coste
    est.permiso_arqueo = True
    ajustar_faccion(p, "arqueologia", 10)
    ajustar_faccion(p, "autoridades", 10)
    p.decir(tr(AJ.frase("frases_permiso", euros=f"{coste} €")))
    return True


def avanzar_rival(p):
    """Simula la presión de un equipo competidor intentando adelantarse al sitio."""
    est = _est(p)
    est.progreso_rival = min(100, int(est.progreso_rival) + AJ.entero("avance_rival_turno"))
    p.decir(tr(AJ.frase("frases_rival", pct=est.progreso_rival)))
    return est.progreso_rival


def ajustar_faccion(p, faccion, delta):
    """Actualiza la reputación con cualquier facción definida por datos o mods (sin lista cerrada)."""
    fac = str(faccion or "").strip()
    if not fac:
        return False
    faccion = fac
    est = _est(p)
    rep = dict(est.reputacion_facciones)
    rep[faccion] = int(rep.get(faccion, 0)) + int(delta)
    est.reputacion_facciones = rep
    return True


def gancho_capitulo(p, siguiente=True):
    """Expone el estado narrativo genérico para encadenar capítulos y finales en misiones."""
    est = _est(p)
    if siguiente:
        est.capitulo_serie = int(est.capitulo_serie) + 1
    rep = est.reputacion_facciones or {}
    dominante = max(rep, key=lambda k: rep[k]) if rep else "arqueologia"
    p.decir(tr(AJ.frase("frases_final", cap=est.capitulo_serie, fac=tr(dominante))))
    return {"capitulo": est.capitulo_serie, "faccion_dominante": dominante}


def _abrir_menu_exp(p, titulo, opciones):
    app = getattr(p, "app", None)
    if app is None:
        return None
    m = None

    def _hacer(fn):
        def _f():
            fn()
            if m is not None:
                m.refrescar(False)
        return _f

    ops = [Opcion(label, _hacer(fn), ayuda=ayuda) for label, fn, ayuda in opciones]
    m = Menu(app, titulo, ops)
    app.abrir(m)
    return m


def menu_intel(p):
    """Menú accesible de prospección, permisos y facciones."""
    est = _est(p)
    return _abrir_menu_exp(p, tr("Prospección, permisos y facciones"), [
        (tr("Registrar rumor de exploración"),
         lambda: registrar_rumor(p, tr("Pista registrada en la comarca")),
         tr("Apunta un rumor útil para descubrir nuevos sitios de expedición.")),
        (tr("Solicitar permiso arqueológico"),
         lambda: comprar_permiso_arqueo(p),
         tr("Tramita un permiso legal para excavar o prospectar zonas protegidas.")),
        (tr("Consultar progreso rival ({p}%)").format(p=est.progreso_rival),
         lambda: avanzar_rival(p),
         tr("Observa y avanza el progreso del equipo rival por la zona.")),
    ])


@registrar
class ExpedicionIntel(Subsistema):
    nombre = "expedicion_intel"

    def si(self):
        return bool(self.p.cfg["expedicion_intel"]) and contenido.permite(self.p, "expedicion_intel")

    def activo(self, p=None):
        return self.si()

    def opciones_lugar(self, l):
        p = getattr(self, "p", None)
        if p is None or not self.si() or l is None or not getattr(l, "id", None):
            return []
        tipo = str(getattr(l, "tipo", "") or "").lower()
        if tipo not in ("museo", "cementerio", "bar", "ruinas"):
            return []
        return [Opcion(tr("Prospección, permisos y facciones"), lambda: menu_intel(p),
                       ayuda=tr("Rumores, fragmentos de mapa, permisos legales, equipos rivales y facciones."))]
