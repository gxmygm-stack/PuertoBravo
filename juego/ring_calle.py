"""Las peleas clandestinas y la denuncia (1.8.8): el lado turbio y el lado cívico del combate urbano.

- Desde el móvil contactas con el ring clandestino: eliges una pelea (los niveles están en evolucion.json,
  «luchas_ring»), pagas la entrada y peleas una vez al día. La probabilidad de ganar sale de tu nivel de pelea, de los
  combates de boxeo/MMA ganados en el gimnasio y de la dificultad del rival. Puedes pelear limpio o jugar sucio (más
  probabilidad y premio, pero también más daño si pierdes).
- La otra salida es la investigación: una vez al día puedes buscar pistas en la calle; con suficientes pistas puedes
  denunciar el ring a la policía y cobrar una recompensa cívica que sube tu reputación (y se audita con contenido.ingreso).
- Los premios del ring se justifican como ingresos de «bajos_fondos» (delitos); la opción requiere la capacidad de delitos.
- Todo el texto visible pasa por tr(); los números y las frases se editan en Ajustes y en los datos.

Subsistema p.sis.ring_calle; el estado en j.ring_calle (estado_ring_calle.py).
"""
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros

AJ = Ajustes("ring_calle", {
    "pistas_necesarias": 3, "prob_investigar": 55, "horas_investigar": 2.0,
    "recompensa_denuncia": 250, "fama_denuncia": 2.0,
    "sucio_bonus": 15, "sucio_premio": 25, "sucio_dano": 5,
}, {
    "frases_sin_salud": [tr("No estás en condiciones de pelear ahora mismo: necesitas al menos {n} de salud.")],
    "frases_hoy": [tr("Ya has peleado hoy. Los contactos del ring no te llaman otra vez hasta mañana.")],
    "frases_ganar": [tr("Ganas la pelea en {nombre}: te llevas {euros} y sumas fama en la calle.")],
    "frases_ganar_sucio": [tr("Ganas la pelea en {nombre} con trampas: te llevas {euros} y sumas fama en la calle.")],
    "frases_perder": [tr("Pierdes la pelea en {nombre}: te dejan magullado y pierdes {dano} de salud.")],
    "frases_investigado_hoy": [tr("Ya has estado preguntando por el ring hoy.")],
    "frases_sin_pista": [tr("Rondas por los bares, pero nadie se atreve a hablar del ring esta vez.")],
    "frases_pista": [tr("Apuntas una pista nueva sobre el ring ({n} de {total}).")],
    "frases_listo": [tr("Ya tienes pruebas suficientes para denunciarlo.")],
    "frases_sin_pistas_denunciar": [tr("Necesitas {total} pistas para denunciar el ring; ahora tienes {n}.")],
    "frases_denuncia": [tr("Llevas las pruebas a la policía: desmantelan el ring del barrio. Cobras {euros} de recompensa y tu reputación sube.")],
}, cero=("prob_investigar", "fama_denuncia", "sucio_bonus", "sucio_premio", "sucio_dano"))

AZAR = random.Random()
LUCHAS = []
_LUCHAS_DE_SERIE = [
    {"id": "callejera", "nombre": "una pelea callejera", "coste": 10, "premio": 60, "dificultad": 20, "horas": 1.0, "salud_min": 25, "sonido": "campana_ring"},
    {"id": "jaula", "nombre": "la jaula del almacén", "coste": 50, "premio": 280, "dificultad": 40, "horas": 2.0, "salud_min": 35, "sonido": "campana_ring"},
    {"id": "campeonato", "nombre": "el campeonato del puerto", "coste": 150, "premio": 900, "dificultad": 65, "horas": 3.0, "salud_min": 50, "sonido": "campana_ring"},
]


def configurar(datos):
    luchas = [dict(x) for x in datos.get("luchas_ring", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    LUCHAS[:] = luchas or [dict(x) for x in _LUCHAS_DE_SERIE]


def lucha(ident):
    return next((x for x in LUCHAS if x.get("id") == ident), None)


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _num(d, k, por):
    try:
        return float(d.get(k, por) if d.get(k) is not None else por)
    except (TypeError, ValueError):
        return float(por)


@registrar
class RingCalle(Subsistema):
    nombre = "ring_calle"

    def si(self):
        return _cfg(self.p, "ring_calle") is not False and contenido.permite(self.p, "bajos_fondos")

    def st(self):
        return self.j.ring_calle

    def _nivel_pelea(self):
        try:
            return int(self.p.nivel("pelea"))
        except (AttributeError, TypeError, ValueError):
            return 0

    def probabilidad(self, s, sucio=False):
        base = 50.0 + 6.0 * self._nivel_pelea()
        try:
            base += 2.0 * (int(self.j.stats.get("boxeo", 0) or 0) + int(self.j.stats.get("mma", 0) or 0))
        except (AttributeError, TypeError, ValueError):
            pass
        if sucio:
            base += AJ("sucio_bonus")
        return max(5.0, min(95.0, base - _num(s, "dificultad", 30)))

    def pelear(self, ident, sucio=False, azar=AZAR):
        if not self.si():
            return ""
        s = lucha(ident)
        if s is None:
            return ""
        p, st = self.p, self.st()
        if st.ultimo == int(getattr(p, "dia", 0) or 0):
            return AJ.frase("frases_hoy")
        minimo = _num(s, "salud_min", 1)
        try:
            salud = float(p.j.salud)
        except (AttributeError, TypeError, ValueError):
            salud = 100.0
        if salud < minimo:
            return AJ.frase("frases_sin_salud", n=int(minimo))
        coste = int(round(_num(s, "coste", 0)))
        if coste > 0 and not p.pagar(coste):
            return ""
        st.ultimo = int(getattr(p, "dia", 0) or 0)
        horas = _num(s, "horas", 0)
        if horas > 0 and hasattr(p, "pasar_horas"):
            p.pasar_horas(horas)
        if hasattr(p, "son"):
            p.son(str(s.get("sonido") or "campana_ring"), vol=0.6)
        stats = dict(st.stats or {})
        gana = azar.random() * 100 < self.probabilidad(s, sucio)
        if gana:
            premio = int(round(_num(s, "premio", 0) * (1.0 + (AJ("sucio_premio") / 100.0 if sucio else 0.0))))
            stats["ganadas"] = int(stats.get("ganadas", 0) or 0) + 1
            stats["premios"] = int(stats.get("premios", 0) or 0) + premio
            st.stats = stats
            contenido.ingreso(p, "bajos_fondos", max(0, premio))
            if premio > 0:
                p.dar_dinero(premio)
            if hasattr(p, "ganar_xp"):
                p.ganar_xp("pelea", 25 if not sucio else 18)
            return AJ.frase("frases_ganar_sucio" if sucio else "frases_ganar", nombre=s["nombre"], euros=euros(premio))
        dano = int(round(10 + _num(s, "dificultad", 20) * 0.3 + (AJ("sucio_dano") if sucio else 0)))
        p.j.salud = max(1.0, salud - dano)
        stats["perdidas"] = int(stats.get("perdidas", 0) or 0) + 1
        st.stats = stats
        return AJ.frase("frases_perder", nombre=s["nombre"], dano=dano)

    def investigar(self, azar=AZAR):
        if not self.si():
            return ""
        p, st = self.p, self.st()
        dia = int(getattr(p, "dia", 0) or 0)
        if st.ultima_investigacion == dia:
            return AJ.frase("frases_investigado_hoy")
        st.ultima_investigacion = dia
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("horas_investigar"))
        total = max(1, AJ.entero("pistas_necesarias"))
        if azar.random() * 100 >= AJ("prob_investigar"):
            return AJ.frase("frases_sin_pista")
        st.pistas = int(st.pistas or 0) + 1
        stats = dict(st.stats or {})
        stats["pistas"] = int(stats.get("pistas", 0) or 0) + 1
        st.stats = stats
        t = AJ.frase("frases_pista", n=min(st.pistas, total), total=total)
        if st.pistas >= total:
            t += " " + AJ.frase("frases_listo")
        return t

    def denunciar(self, azar=AZAR):
        if not self.si():
            return ""
        p, st = self.p, self.st()
        total = max(1, AJ.entero("pistas_necesarias"))
        tengo = int(st.pistas or 0)
        if tengo < total:
            return AJ.frase("frases_sin_pistas_denunciar", total=total, n=tengo)
        st.pistas = 0
        premio = max(0, AJ.entero("recompensa_denuncia"))
        contenido.ingreso(p, "vida", premio)
        if premio > 0:
            p.dar_dinero(premio)
        if hasattr(p, "cambiar_ciudadania"):
            p.cambiar_ciudadania(AJ("fama_denuncia"))
        stats = dict(st.stats or {})
        stats["denuncias"] = int(stats.get("denuncias", 0) or 0) + 1
        st.stats = stats
        return AJ.frase("frases_denuncia", euros=euros(premio))

    # ------------------------------------------------------------------ menús
    def menu(self):
        p = self.p
        app = p.app

        def decir(fn):
            def f():
                t = fn()
                if t:
                    app.decir(t, True)
                m.refrescar(False)
            return f

        def abrir_lucha(s):
            def abrir():
                def volver():
                    app.cerrar(sm)
                    m.refrescar(False)

                def pelear(sucio):
                    def f():
                        t = self.pelear(s["id"], sucio=sucio)
                        if t:
                            app.decir(t, True)
                        volver()
                    return f
                sm = Menu(app, s["nombre"], [
                    Opcion(tr("Pelear limpio: {p} por ciento de ganar").format(p=round(self.probabilidad(s, False))),
                           pelear(False), ayuda=tr("Sin trampas: si pierdes, el daño es el normal.")),
                    Opcion(tr("Jugar sucio: {p} por ciento de ganar y un {x} por ciento más de premio").format(
                                p=round(self.probabilidad(s, True)), x=int(AJ("sucio_premio"))),
                           pelear(True), ayuda=tr("Más probabilidad y premio, pero si pierdes te duele más.")),
                    Opcion(tr("Volver"), volver),
                ])
                app.abrir(sm)
            return abrir

        def ops():
            st = self.st()
            total = max(1, AJ.entero("pistas_necesarias"))
            lista = [Opcion(lambda: tr("Pistas sobre el ring: {n} de {total}").format(n=int(st.pistas or 0), total=total),
                            ayuda=tr("Cada día puedes investigar para reunir pruebas y denunciar el ring."))]
            for s in LUCHAS:
                lista.append(Opcion(
                    tr("Pelear en {nombre}: entrada {euros}, premio {euros}").format(
                        nombre=s["nombre"], euros=euros(int(round(_num(s, "coste", 0)))),
                        premio=euros(int(round(_num(s, "premio", 0))))),
                    abrir_lucha(s),
                    ayuda=tr("Dificultad {d}. Puedes pelear limpio o jugar sucio; solo una pelea al día.").format(d=round(_num(s, "dificultad", 30)))))
            lista.append(Opcion(tr("Investigar el ring en la calle: {h} horas").format(h=AJ("horas_investigar")),
                                decir(self.investigar),
                                ayuda=tr("Una vez al día; puedes encontrar una pista o volver con las manos vacías.")))
            lista.append(Opcion(lambda: tr("Denunciar el ring a la policía ({n} de {total} pistas)").format(
                                    n=int(st.pistas or 0), total=total),
                                decir(self.denunciar),
                                ayuda=tr("Con las pistas suficientes, desmantelan el ring y cobras una recompensa cívica.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Las peleas clandestinas y la denuncia"), ops)
        app.abrir(m)
        return m

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Peleas clandestinas y denuncia"), self.menu,
                        ayuda=tr("Pelear en el ring por dinero, reunir pistas o denunciarlo a la policía."))]


def opciones(si_no):
    return [si_no("ring_calle", tr("Peleas clandestinas y denuncia"),
                  tr("Con sí, que es lo de serie, desde el móvil puedes contactar con el ring clandestino: peleas una vez al día por "
                     "dinero (limpio o con trampas), investigas pistas en la calle y puedes denunciarlo a la policía para cobrar una "
                     "recompensa y subir tu reputación. Con no, la opción desaparece de los menús."))]