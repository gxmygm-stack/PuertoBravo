"""Las catacumbas y los hallazgos (1.8.8): incursiones de una vez al día, piezas y dos salidas.

- Desde el cementerio o el móvil bajas a una cripta (los sitios están en data/datos/evolucion.json,
  «sitios_cripta»): pagas los útiles, pasan unas horas y puede salir un objeto antiguo, nada o un derrumbe que
  te quita salud. Solo se puede bajar una vez al día.
- Las piezas se guardan en j.criptas.piezas. Puedes venderlas a un anticuario (dinero, auditado como delito con
  contenido.ingreso(p, «bajos_fondos», total)) o donarlas al museo (prestigio ciudadano con cambiar_ciudadania),
  para que haya salida legal y salida turbia.
- La opción «Catacumbas y hallazgos» se puede apagar; en servidores con la capacidad de delitos apagada no aparece.
- Todo el texto visible pasa por tr(); los números y las frases viven en Ajustes y en los datos, editables.

Subsistema p.sis.criptas; el estado en j.criptas (estado_criptas.py).
"""
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros

AJ = Ajustes("criptas", {
    "precio_joyas": 1.0, "precio_donacion": 1.5, "dano_min": 12, "dano_max": 30,
}, {
    "frases_sin_dinero": [tr("No tienes bastante dinero para los útiles de la incursión.")],
    "frases_hoy": [tr("Ya has bajado hoy a las catacumbas. Vuelve mañana.")],
    "frases_hallazgo": [tr("Entre polvo y telarañas encuentras {pieza}. Vale unos {euros}.")],
    "frases_vacio": [tr("Recorres pasadizos y nichos vacíos. Esta vez no encuentras nada de valor.")],
    "frases_derrumbe": [tr("Un tramo del techo cede: pierdes {dano} de salud y sales a rastras sin nada.")],
    "frases_venta": [tr("Vendes {n} piezas al anticuario por {euros}.")],
    "frases_donacion": [tr("Entregas {n} piezas al museo. Te lo agradecen en público y tu reputación sube.")],
    "frases_sin_piezas": [tr("No llevas piezas de las catacumbas.")],
}, cero=("precio_joyas", "precio_donacion"))

AZAR = random.Random()
SITIOS = []

_SITIOS_DE_SERIE = [
    {"id": "capilla_vieja", "nombre": "la capilla vieja", "coste": 25, "horas": 2.0, "riesgo_pct": 18, "hallazgo_pct": 55,
     "valor_min": 40, "valor_max": 160, "piezas": ["una moneda de plata", "una lucerna de bronce", "un anillo de latón"]},
    {"id": "panteon_noble", "nombre": "el panteón noble", "coste": 60, "horas": 3.0, "riesgo_pct": 30, "hallazgo_pct": 50,
     "valor_min": 90, "valor_max": 380, "piezas": ["un broche de azabache", "una estatuilla de terracota", "un anillo de sello"]},
    {"id": "catacumbas", "nombre": "las catacumbas del puerto", "coste": 120, "horas": 4.0, "riesgo_pct": 42, "hallazgo_pct": 60,
     "valor_min": 180, "valor_max": 750, "piezas": ["un cáliz de estaño", "una máscara funeraria", "un relicario de hueso"]},
]


def configurar(datos):
    sitios = [dict(s) for s in datos.get("sitios_cripta", []) if isinstance(s, dict) and s.get("id") and s.get("nombre")]
    SITIOS[:] = sitios or [dict(s) for s in _SITIOS_DE_SERIE]
    for s in SITIOS:
        if not isinstance(s.get("piezas"), list) or not s["piezas"]:
            s["piezas"] = [tr("una pieza antigua")]


def sitio(ident):
    return next((s for s in SITIOS if s.get("id") == ident), None)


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
class Criptas(Subsistema):
    nombre = "criptas"

    def si(self):
        return _cfg(self.p, "criptas") is not False and contenido.permite(self.p, "bajos_fondos")

    def st(self):
        return self.j.criptas

    def piezas(self):
        st = self.st()
        if not isinstance(st.piezas, list):
            st.piezas = []
        return st.piezas

    def valor_total(self):
        return int(round(sum(float(x.get("valor", 0) or 0) for x in self.piezas() if isinstance(x, dict)) * AJ("precio_joyas")))

    def explorar(self, ident, azar=AZAR):
        if not self.si():
            return ""
        s = sitio(ident)
        if s is None:
            return ""
        p, st = self.p, self.st()
        if st.ultimo == int(getattr(p, "dia", 0) or 0):
            return AJ.frase("frases_hoy")
        coste = int(round(_num(s, "coste", 0)))
        if coste > 0 and not p.pagar(coste):
            return AJ.frase("frases_sin_dinero")
        st.ultimo = int(getattr(p, "dia", 0) or 0)
        horas = _num(s, "horas", 0)
        if horas > 0 and hasattr(p, "pasar_horas"):
            p.pasar_horas(horas)
        stats = dict(st.stats or {})
        stats["incursiones"] = int(stats.get("incursiones", 0) or 0) + 1
        st.stats = stats
        if azar.random() * 100 < _num(s, "riesgo_pct", 0):
            dano = int(round(azar.uniform(AJ("dano_min"), AJ("dano_max"))))
            p.j.salud = max(1.0, float(p.j.salud) - dano)
            p.son("derrumbe", vol=0.7)
            return AJ.frase("frases_derrumbe", rng=azar, dano=dano)
        if azar.random() * 100 < _num(s, "hallazgo_pct", 0):
            nombres = list(s.get("piezas") or [tr("una pieza antigua")])
            nombre = azar.choice(nombres)
            valor = int(round(azar.uniform(_num(s, "valor_min", 10), _num(s, "valor_max", 100))))
            self.piezas().append({"nombre": nombre, "valor": valor, "sitio": ident})
            stats["hallazgos"] = int(stats.get("hallazgos", 0) or 0) + 1
            st.stats = stats
            p.son("recoger", vol=0.6)
            return AJ.frase("frases_hallazgo", rng=azar, pieza=nombre, euros=euros(valor))
        p.son("hojas_rama", vol=0.4)
        return AJ.frase("frases_vacio", rng=azar)

    def vender(self):
        if not self.si():
            return ""
        piezas = self.piezas()
        if not piezas:
            return AJ.frase("frases_sin_piezas")
        n = len(piezas)
        total = self.valor_total()
        self.st().piezas = []
        contenido.ingreso(self.p, "bajos_fondos", max(0, total))
        if total > 0:
            self.p.dar_dinero(total)
        st = self.st()
        stats = dict(st.stats or {})
        stats["vendidas"] = int(stats.get("vendidas", 0) or 0) + n
        stats["valor"] = int(stats.get("valor", 0) or 0) + total
        st.stats = stats
        self.p.son("dinero", cat="interfaz")
        return AJ.frase("frases_venta", n=n, euros=euros(total))

    def donar(self):
        if not self.si():
            return ""
        piezas = self.piezas()
        if not piezas:
            return AJ.frase("frases_sin_piezas")
        n = len(piezas)
        self.st().piezas = []
        if hasattr(self.p, "cambiar_ciudadania"):
            self.p.cambiar_ciudadania(round(n * AJ("precio_donacion"), 2))
        st = self.st()
        stats = dict(st.stats or {})
        stats["donadas"] = int(stats.get("donadas", 0) or 0) + n
        st.stats = stats
        self.p.son("recoger", vol=0.5)
        return AJ.frase("frases_donacion", n=n)

    # ------------------------------------------------------------------ menús
    def menu(self):
        p = self.p
        app = p.app

        def hacer(ident):
            def f():
                t = self.explorar(ident)
                if t:
                    app.decir(t, True)
                app.cerrar(m)
            return f

        def vender():
            t = self.vender()
            if t:
                app.decir(t, True)
            app.cerrar(m)

        def donar():
            t = self.donar()
            if t:
                app.decir(t, True)
            app.cerrar(m)

        def ops():
            lista = [Opcion(lambda: tr("Piezas guardadas: {n}, unos {euros}").format(
                                n=len(self.piezas()), euros=euros(self.valor_total())),
                            ayuda=tr("Campo de las catacumbas. Solo se puede bajar una vez al día."))]
            for s in SITIOS:
                lista.append(Opcion(
                    tr("{nombre}: cuesta {euros}, {h} horas; {r} por ciento de derrumbe").format(
                        nombre=s["nombre"], euros=euros(int(round(_num(s, "coste", 0)))), h=_num(s, "horas", 0),
                        r=round(_num(s, "riesgo_pct", 0))),
                    hacer(s["id"]),
                    ayuda=tr("Puede salir una pieza de entre {a} y {b} euros, o nada. Si hay derrumbe pierdes salud.").format(
                        a=int(_num(s, "valor_min", 0)), b=int(_num(s, "valor_max", 0)))))
            if self.piezas():
                lista.append(Opcion(lambda: tr("Vender las piezas al anticuario: {euros}").format(euros=euros(self.valor_total())),
                                    vender, ayuda=tr("Dinero rápido, aunque es un negocio turbio.")))
                lista.append(Opcion(tr("Donar las piezas al museo"), donar,
                                    ayuda=tr("Sin dinero, pero te lo agradecen en público y sube tu reputación.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Las catacumbas y los hallazgos"), ops)
        app.abrir(m)
        return m

    def opciones_lugar(self, refrescar=None):
        if not self.si():
            return []
        return [Opcion(tr("Bajar a las catacumbas: {n} piezas guardadas").format(n=len(self.piezas())), self.menu,
                       ayuda=tr("Explorar una cripta una vez al día, encontrar piezas y venderlas o donarlas al museo."))]

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Catacumbas y hallazgos"), self.menu,
                        ayuda=tr("Bajar a las catacumbas una vez al día, encontrar piezas y venderlas o donarlas al museo."))]


def opciones(si_no):
    return [si_no("criptas", tr("Catacumbas y hallazgos"),
                  tr("Con sí, que es lo de serie, desde el cementerio o el móvil puedes bajar una vez al día a una cripta: cuesta dinero y "
                     "horas, puede darte una pieza antigua o un derrumbe, y las piezas se venden al anticuario o se donan al museo. "
                     "Con no, la opción desaparece de los menús."))]