"""El registro unificado de productos del campo: existencias, calidad, categoría y trazabilidad.

- Reúne en una sola lista lo que hay en el huerto (cosecha), la ganadería (productos, carne, despojos,
  estiércol) y el bosque (troncos y tablones), sin duplicar almacenes ni romper las mecánicas que ya existen.
- Cada lote tiene identificador, nombre, categoría (fruta, verdura, lácteo, carne, madera...), origen, cantidad y
  calidad (normal, buena o excelente). La calidad se puede fijar desde el editor o desde el propio juego.
- Consumir(id, n) saca la cantidad pedida de los orígenes disponibles, empezando por la mejor calidad, y deja
  constancia del consumo (día, cantidad y origen) para la trazabilidad.
- Opción «Registro de productos»: sí o no. En un servidor va con la vida diaria (contenido.py).
- Números y frases en evolucion.json (sección «registro_productos») y su esquema en el editor.
  Subsistema p.sis.registro_productos; estado en j.registro_productos (estado_registro_productos.py).
"""
from . import contenido
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("registro_productos", {
    "max_lotes": 50,
    "calidad_buena_pct": 15,
    "calidad_excelente_pct": 5,
}, {
    "frases_sin_nada": ["No hay existencias en el registro de productos."],
    "frases_consumo": ["Sacas {n} de {producto} ({calidad}) con origen {origen}."],
    "frases_no_hay": ["No hay bastante {producto} en el registro."],
    "frases_calidad": ["El lote de {producto} pasa a calidad {calidad}."],
    "frases_calidad_mala": ["La calidad tiene que ser normal, buena o excelente."],
})

CALIDADES = ("normal", "buena", "excelente")
CATEGORIAS = {
    "fruta": ("manzana", "pera", "naranja", "limon", "melocoton", "cereza", "ciruela", "uva", "higo", "granada", "platano", "fresa", "sandia", "melon", "almendra", "nuez", "avellana"),
    "verdura": ("tomate", "lechuga", "cebolla", "patata", "zanahoria", "calabacin", "pimiento", "berenjena", "pepino", "ajo", "judia", "guisante", "haba", "acelga", "espinaca", "col", "repollo", "brocoli", "coliflor", "puerro", "ajo_puerro"),
    "lacteo": ("leche", "leche_cabra", "queso", "yogur", "mantequilla", "cuajada", "nata"),
    "huevo": ("huevos", "huevo"),
    "lana": ("lana",),
    "carne": ("carne", "pollo", "conejo", "cordero", "cerdo", "ternera", "pavo", "caza", "jabali", "ciervo"),
    "madera": ("troncos", "tablones", "lena", "corcho"),
}
_ORIGENES = ("huerto", "ganaderia", "bosque", "despojos", "estiercol")


def categoria_de(ident):
    k = str(ident or "").lower()
    for cat, ids in CATEGORIAS.items():
        if k == cat or k.startswith(cat + "_") or any(k == x or k.startswith(x + "_") for x in ids):
            return cat
    if any(x in k for x in ("madera", "tronco", "tablon", "pino", "roble", "chopo", "eucalipto")):
        return "madera"
    if any(x in k for x in ("leche", "queso", "yogur", "mantequilla")):
        return "lacteo"
    return "otros"


def nombre_de(p, ident):
    k = str(ident)
    for sis, fn in ((getattr(p.sis, "huerto", None), "producto"),):
        try:
            f = getattr(sis, fn, None)
            x = f(k) if callable(f) else None
            if isinstance(x, dict) and x.get("nombre"):
                return str(x["nombre"])
        except (AttributeError, KeyError, TypeError):
            pass
    return k.replace("_", " ")


@registrar
class RegistroProductos(Subsistema):
    nombre = "registro_productos"

    def conectar(self, eventos):
        pass

    def si(self):
        return bool(self.p.cfg["registro_productos"]) and contenido.permite(self.p, "registro_productos")

    def st(self):
        return self.p.j.registro_productos

    def _stat(self, clave, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[clave] = int(st.stats.get(clave, 0) or 0) + int(n)

    def calidad(self, origen, ident):
        return str((self.st().calidades or {}).get(f"{origen}:{ident}", "normal"))

    def calificar(self, origen, ident, calidad):
        if calidad not in CALIDADES:
            self.p.decir(AJ.frase("frases_calidad_mala"), True)
            return False
        st = self.st()
        if not isinstance(st.calidades, dict):
            st.calidades = {}
        st.calidades[f"{origen}:{ident}"] = calidad
        self._stat("calidad_" + calidad)
        self.p.decir(AJ.frase("frases_calidad", producto=nombre_de(self.p, ident), calidad=calidad), True)
        return True

    # ------------------------------------------------------------------ lotes
    def lotes(self):
        """Todos los lotes disponibles, con su origen, categoría, cantidad y calidad."""
        if not self.si():
            return []
        p = self.p
        out = []

        def add(origen, ident, cantidad, unidad="kg"):
            try:
                n = float(cantidad or 0)
            except (TypeError, ValueError):
                n = 0.0
            if n <= 0:
                return
            out.append({"origen": origen, "id": str(ident), "nombre": nombre_de(p, ident),
                        "categoria": categoria_de(ident), "cantidad": round(n, 2), "unidad": unidad,
                        "calidad": self.calidad(origen, ident), "trazable": True})

        j = p.j
        try:
            if p.sis.huerto.si():
                for k, v in (j.huerto.cosecha or {}).items():
                    add("huerto", k, v)
        except (AttributeError, KeyError, TypeError):
            pass
        try:
            if p.sis.ganaderia.activa():
                g = j.ganaderia
                for k, v in (g.productos or {}).items():
                    add("ganaderia", k, v)
                for k, v in (g.carne or {}).items():
                    add("ganaderia", "carne_" + str(k), v)
                for k, v in (g.despojos or {}).items():
                    add("despojos", k, v)
                add("estiercol", "estiercol", g.estiercol)
        except (AttributeError, KeyError, TypeError):
            pass
        try:
            if p.sis.bosque.si():
                b = j.bosque
                for k, v in (b.troncos or {}).items():
                    add("bosque", "troncos_" + str(k), v)
                for k, v in (b.tablones or {}).items():
                    add("bosque", "tablones_" + str(k), v)
        except (AttributeError, KeyError, TypeError):
            pass
        max_l = max(1, AJ.entero("max_lotes"))
        return out[:max_l]

    def existencias(self, ident):
        return round(sum(x["cantidad"] for x in self.lotes() if x["id"] == ident), 2)

    def resumen(self):
        res = {}
        for x in self.lotes():
            c = res.setdefault(x["categoria"], {"lotes": 0, "cantidad": 0.0})
            c["lotes"] += 1
            c["cantidad"] = round(c["cantidad"] + x["cantidad"], 2)
        return res

    # ------------------------------------------------------------------ consumir con trazabilidad
    def _sacar_de(self, origen, ident, n):
        p, j = self.p, self.p.j
        sacado = 0.0
        if origen == "huerto":
            cos = j.huerto.cosecha or {}
            k = ident if ident in cos else None
            if k is not None:
                hay = float(cos.get(k, 0) or 0)
                sacado = min(hay, n)
                if sacado > 0:
                    cos[k] = round(hay - sacado, 2)
                    if cos[k] <= 0:
                        cos.pop(k, None)
        elif origen == "ganaderia":
            g = p.sis.ganaderia
            if ident in (getattr(j.ganaderia, "productos", {}) or {}):
                sacado = float(g.quitar(ident, n) or 0)
        elif origen == "bosque":
            b = j.bosque
            for pila, pref in ((b.troncos, "troncos_"), (b.tablones, "tablones_")):
                if ident.startswith(pref):
                    k = ident[len(pref):]
                    hay = float((pila or {}).get(k, 0) or 0)
                    sacado = min(hay, n)
                    if sacado > 0:
                        pila[k] = round(hay - sacado, 2)
                        if pila[k] <= 0:
                            pila.pop(k, None)
                    break
        return sacado

    def consumir(self, ident, n=1, motivo=""):
        n = max(0.0, float(n or 0))
        if n <= 0:
            return 0.0
        lotes = [x for x in self.lotes() if x["id"] == ident]
        if not lotes:
            self.p.decir(AJ.frase("frases_no_hay", producto=nombre_de(self.p, ident)), True)
            return 0.0
        orden = {c: i for i, c in enumerate(CALIDADES)}
        lotes.sort(key=lambda x: -orden.get(x["calidad"], 0))
        restante, total = n, 0.0
        for x in lotes:
            if restante <= 1e-9:
                break
            toma = self._sacar_de(x["origen"], ident, min(restante, x["cantidad"]))
            if toma <= 0:
                continue
            restante -= toma
            total += toma
            st = self.st()
            if not isinstance(st.consumos, list):
                st.consumos = []
            st.consumos.append({"dia": int(self.p.dia), "id": ident, "cantidad": round(toma, 2),
                                "origen": x["origen"], "calidad": x["calidad"], "motivo": str(motivo or "")})
            st.consumos = st.consumos[-30:]
            self._stat("consumido_" + x["origen"], int(round(toma)) or 1)
        if total <= 0:
            self.p.decir(AJ.frase("frases_no_hay", producto=nombre_de(self.p, ident)), True)
            return 0.0
        self._stat("consumos")
        return round(total, 2)

    def estado_txt(self):
        lotes = self.lotes()
        if not lotes:
            return AJ.frase("frases_sin_nada")
        partes = [f"{x['nombre']}: {x['cantidad']:g} {x['unidad']} ({x['origen']}, {x['calidad']})" for x in lotes[:12]]
        return ". ".join(partes) + "."

    def opciones_campo(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(lambda: self.estado_txt(),
                        ayuda=tr("Existencias reunidas del huerto, la ganadería y el bosque, con su origen y calidad."))]

    def menu(self):
        p, app = self.p, self.p.app
        m = None

        def ops():
            res = [Opcion(self.estado_txt(), lambda: None, ayuda=tr("Los lotes disponibles con su origen y calidad."))]
            for x in self.lotes():
                res.append(Opcion(tr("{producto}: {n} {unidad} · {origen} · {calidad}").format(
                    producto=x["nombre"], n=x["cantidad"], unidad=x["unidad"], origen=x["origen"], calidad=x["calidad"]),
                    lambda x=x: self.consumir(x["id"], 1, "menu"), callado=True,
                    ayuda=tr("Saca 1 del lote y lo apunta en la trazabilidad.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return res
        m = Menu(app, tr("Registro unificado de productos"), ops)
        app.abrir(m)
        return m

    def opciones_lugar(self, l):
        if not self.si() or l is None:
            return []
        try:
            from . import trabajos_mundo as TM
            if not getattr(l, "id", None) or TM.campo_de(l) is None:
                return []
        except (ImportError, AttributeError):
            return []
        return [Opcion(tr("Registro unificado de productos"), self.menu,
                       ayuda=tr("Existencias, calidad y trazabilidad de lo que produce tu granja y tu bosque."))]


def opciones(si_no):
    return [si_no("registro_productos", tr("El registro unificado de productos del campo"),
                  tr("Con sí, que es lo de serie, puedes consultar en la cooperativa las existencias del huerto, la ganadería y el bosque, su calidad y su trazabilidad. Con no, no aparece."))]
