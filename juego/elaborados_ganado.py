"""Los elaborados del ganado: de la leche, la carne, la lana, los despojos y el estiércol salen productos con valor.

- En «Tu granja» aparece «Elaborados del ganado»: yogur, nata, requesón, jamón curado, chorizo, salchichón, madejas y
  mantas de lana, harina de huesos, compost y pienso compuesto. Cada receta gasta una materia prima de la granja
  (ganadería, silo o huerto), tarda sus horas y deja el producto en el almacén de elaborados.
- El pienso compuesto no se guarda para vender: va directo al almacén de pienso del ganado (ganaderia.st.pienso).
- Lo elaborado se vende en la cooperativa desde el mismo menú; el ingreso pasa por contenido.ingreso(..., "vida", ...).
- Los números, las recetas y las frases están en evolucion.json (secciones «elaborados_ganado» y
  «recetas_elaborados_ganado»), con su esquema en el editor. Subsistema p.sis.elaborados_ganado; estado en
  j.elaborados_ganado (estado_elaborados_ganado.py).
"""
import random

from . import contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("elaborados_ganado", {
    "elaborar_horas": 2.0,        # horas por defecto si la receta no trae las suyas
    "precio_var": 8,              # cuánto cambia el precio de un día a otro, por ciento
}, {
    "frases_elaborar": ["Elaboras {lote}: gastas {cantidad} de {entrada} y te quedan {salida}."],
    "frases_sin_sitio": ["No tienes bastante {entrada}: hacen falta {cantidad} y te quedan {hay}."],
    "frases_pienso": ["Mueles y mezclas {cantidad} de {entrada}: añades {salida} de pienso al almacén del ganado."],
    "frases_venta": ["La cooperativa se lleva tus elaborados del ganado: {lista}. Te paga {euros}."],
    "frases_nada": ["No tienes elaborados del ganado para vender."],
    "frases_receta": ["{nombre}: {entrada} → {salida}"],
})

RECETAS = []      # las de los datos, en orden


def configurar(datos):
    """Lee las recetas de los datos (la llama mundo.py)."""
    RECETAS[:] = [x for x in (datos.get("recetas_elaborados_ganado") or []) if isinstance(x, dict)
                  and x.get("id") and x.get("entrada") and x.get("salida")]


def receta(ident):
    return next((r for r in RECETAS if r.get("id") == ident), None)


@registrar
class ElaboradosGanado(Subsistema):
    nombre = "elaborados_ganado"

    def st(self):
        return self.p.j.elaborados_ganado

    def si(self):
        return bool(self.p.cfg["elaborados_ganado"]) and bool(self.p.cfg["granja"]) and bool(self.p.j.mundo_vida.granja) \
            and contenido.permite(self.p, "elaborados_ganado")

    def _stat(self, que, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[que] = int(st.stats.get(que, 0) or 0) + int(n)

    def _fuente(self, r):
        nombre = str(r.get("origen") or "ganaderia")
        if nombre == "silo":
            sub = self.p.sis.agronomia
            return sub if (self.p.cfg["agronomia"] and contenido.permite(self.p, "agronomia")) else None
        sub = getattr(self.p.sis, nombre, None)
        if sub is None:
            return None
        if nombre == "ganaderia":
            return sub if (sub.activa() and contenido.permite(self.p, "ganaderia")) else None
        f = getattr(sub, "si", None)
        return sub if not callable(f) or f() else None

    def _hay(self, r):
        sub = self._fuente(r)
        if sub is None:
            return 0.0
        try:
            return float(sub.existencias(r["entrada"]) or 0)
        except (AttributeError, KeyError, TypeError, ValueError):
            return 0.0

    def _gastar(self, r, cantidad):
        sub = self._fuente(r)
        if sub is None:
            return 0.0
        return float(sub.quitar(r["entrada"], cantidad) or 0)

    def _entrada_txt(self, r):
        return str(r.get("entrada_nombre") or r.get("entrada") or "")

    def _salida_txt(self, r, n=None):
        n = int(r.get("salida", 0) if n is None else n)
        return str(r.get("salida_nombre") or r.get("salida") or "") if n == 1 else str(r.get("salida_varias") or r.get("salida_nombre") or r.get("salida") or "")

    def _falta(self, r):
        return max(0.0, float(r.get("cantidad", 0) or 0) - self._hay(r))

    def _puede(self, r):
        return self.si() and self._falta(r) <= 1e-9

    def _precio(self, r, n=1):
        rid = str(r.get("id") or "")
        factor = 1.0 + random.Random(int(self.p.dia) * 10103 + sum(ord(x) for x in rid)).uniform(-1, 1) * AJ("precio_var") / 100.0
        return float(r.get("precio", 0) or 0) * int(n) * factor

    def _sumar(self, rid, n):
        st = self.st()
        if not isinstance(st.productos, dict):
            st.productos = {}
        st.productos[rid] = int(st.productos.get(rid, 0) or 0) + int(n)

    def elaborar(self, r):
        p = self.p
        if not self.si():
            return 0
        mot = self._falta(r)
        if mot > 1e-9:
            p.decir(AJ.frase("frases_sin_sitio", entrada=self._entrada_txt(r), cantidad=r.get("cantidad", 0), hay=self._hay(r)), True)
            return 0
        r = receta(r.get("id")) or r
        sale = max(1, int(r.get("salida", 1) or 1))
        coste = int(r.get("coste", 0) or 0)
        if coste and not p.pagar(coste):
            return 0
        sacado = self._gastar(r, float(r.get("cantidad", 0) or 0))
        if sacado + 1e-9 < float(r.get("cantidad", 0) or 0):
            return 0
        horas = float(r.get("horas", AJ("elaborar_horas")) or 0)
        if horas > 0:
            p.pasar_horas(horas)
        p.son(str(r.get("sonido") or "cocina_hervir"), cat="interfaz", vol=0.6)
        if r.get("a_pienso"):
            g = p.sis.ganaderia
            g.st().pienso = round(float(g.st().pienso or 0) + sale, 2)
            self._stat("pienso", sale)
            p.decir(AJ.frase("frases_pienso", cantidad=r.get("cantidad", 0), entrada=self._entrada_txt(r), salida=sale), True)
        else:
            self._sumar(r["id"], sale)
            self._stat("elaborado", sale)
            p.decir(AJ.frase("frases_elaborar", lote=self._salida_txt(r, sale), cantidad=r.get("cantidad", 0),
                             entrada=self._entrada_txt(r), salida=sale), True)
        return sale

    def existencias(self, rid):
        return max(0, int((self.st().productos or {}).get(rid, 0) or 0)) if self.si() else 0

    def total(self):
        return sum(self.existencias(r["id"]) for r in RECETAS)

    def valor(self):
        total = 0.0
        for r in RECETAS:
            total += self._precio(r, self.existencias(r["id"]))
        return int(round(total))

    def vender(self):
        p = self.p
        if not self.si():
            return 0
        piezas, total = [], 0.0
        for r in RECETAS:
            n = self.existencias(r["id"])
            if n <= 0:
                continue
            total += self._precio(r, n)
            piezas.append(f"{n} × {str(r.get('nombre', r['id']))}")
        if not piezas:
            p.decir(AJ.frase("frases_nada"), True)
            return 0
        # todas las recetas conocidas quedan vendidas; se conserva lo de mods desconocidos
        st = self.st()
        st.productos = {k: v for k, v in (st.productos or {}).items() if receta(k) is None}
        importe = max(1, int(round(total)))
        p.pasar_horas(1)
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("vendido", len(piezas))
        self._stat("euros", importe)
        p.son("dinero", cat="interfaz")
        p.decir(AJ.frase("frases_venta", lista=", ".join(piezas), euros=euros(importe)), True)
        return importe

    # ------------------------------------------------------------------ menús
    def _menu(self, refrescar=None):
        p, app = self.p, self.p.app
        m = None

        def ops():
            res = []
            for r in RECETAS:
                nombre = str(r.get("nombre", r["id"]))
                entrada = self._entrada_txt(r)
                salida = self._salida_txt(r, int(r.get("salida", 1) or 1))
                etiqueta = tr("{nombre}: {entrada} → {salida}").format(nombre=nombre, entrada=f"{r.get('cantidad', 0)} × {entrada}", salida=f"{r.get('salida', 1)} × {salida}")
                if self._puede(r):
                    res.append(Opcion(etiqueta, lambda r=r: self._hacer(r, m, refrescar), callado=True,
                                      ayuda=tr("Gasta {cantidad} de {entrada} y tarda {horas} horas. Se guarda en los elaborados del ganado.").format(
                                          cantidad=r.get("cantidad", 0), entrada=entrada, horas=r.get("horas", AJ("elaborar_horas")))))
                else:
                    falta = tr("Te falta {falta} de {entrada}.").format(falta=self._falta(r), entrada=entrada)
                    res.append(Opcion(etiqueta + " · " + falta, ayuda=falta))
            n = self.total()
            if n > 0:
                res.append(Opcion(tr("Vender los elaborados del ganado: {n} cosas, {euros}").format(n=n, euros=euros(self.valor())),
                                  lambda: self._vender_y_refrescar(m, refrescar), callado=True,
                                  ayuda=tr("La cooperativa te lo compra todo al precio del día.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de Tu granja.")))
            return res

        m = Menu(app, tr("Elaborados del ganado: leche, carne, lana y lo que sale de ellos"), ops)
        app.abrir(m)
        return m

    def _hacer(self, r, m, refrescar):
        self.elaborar(r)
        if m is not None:
            m.refrescar(False)
        if refrescar is not None:
            refrescar()

    def _vender_y_refrescar(self, m, refrescar):
        self.vender()
        if m is not None:
            m.refrescar(False)
        if refrescar is not None:
            refrescar()

    def opciones_granja(self, Opcion_, refrescar=None):
        if not self.si() or not RECETAS:
            return []
        return [Opcion_(tr("Elaborados del ganado: {n} recetas").format(n=len(RECETAS)),
                        lambda: self._menu(refrescar), callado=True,
                        ayuda=tr("De la leche, la carne, la lana, los despojos y el estiércol: yogur, curados, tejidos, compost y pienso compuesto."))]

    def opciones_campo(self, Opcion_):
        if not self.si() or not RECETAS:
            return []
        return [Opcion_(tr("Elaborados del ganado"),
                        ayuda=tr("Entra en Tu granja para elaborar y vender lo que sale de tu ganado."))]


def opciones(si_no):
    return [si_no("elaborados_ganado", tr("Los elaborados del ganado: yogur, curados, lana, compost y pienso"),
                  tr("Con sí, que es lo de serie, en Tu granja puedes transformar la leche, la carne, la lana, los despojos y el estiércol "
                     "en yogur, nata, requesón, jamón curado, chorizo, salchichón, madejas y mantas de lana, harina de huesos, compost y "
                     "pienso compuesto, y vender lo elaborado en la cooperativa. Con no, nada de eso."))]