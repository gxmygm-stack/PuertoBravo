"""El menú del día de bares y restaurantes: platos elaborados en tu obrador, demanda diaria y precio de carta.

- En el bar aparece «Menú del día del restaurante»: cada día se eligen hasta tres platos de tu obrador
  (agroindustria.py) y el local paga por ración un 25 % más que en tu puesto.
- Solo se sirven raciones de las que tienes hechas en `j.agroindustria.producto`; cada ración gasta una unidad,
  hay un tope diario de raciones y el ingreso pasa por contenido.ingreso(..., "vida", ...).
- Opción «Menú diario del restaurante»: sí o no. En servidor va con la vida diaria (contenido.py).
- Números y frases en evolucion.json (sección «menu_diario»), con esquema en el editor.
  Subsistema p.sis.menu_diario; estado en j.menu_diario (estado_menu_diario.py).
"""
import random

from . import agroindustria, contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("menu_diario", {
    "raciones_dia": 6,
    "platos_dia": 3,
    "recargo_pct": 25,
    "servir_horas": 0.5,
}, {
    "frases_sin_platos": ["Hoy no tienes platos elaborados que ofrecer al restaurante."],
    "frases_servir": ["Sirves {n} raciones del menú del día: {lista}. Cobras {euros}."],
    "frases_tope": ["Por hoy ya has servido todas las raciones del menú del día. Vuelve mañana."],
})


@registrar
class MenuDiario(Subsistema):
    nombre = "menu_diario"

    def conectar(self, eventos):
        pass

    def si(self):
        return bool(self.p.cfg["menu_diario"]) and contenido.permite(self.p, "menu_diario")

    def st(self):
        return self.p.j.menu_diario

    def _stat(self, k, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[k] = int(st.stats.get(k, 0) or 0) + int(n)

    def _stock(self, rid):
        return int((self.p.j.agroindustria.producto or {}).get(rid, 0) or 0)

    def platos_hoy(self):
        """Hasta platos_dia recetas del obrador, elegidas de forma estable para el día de hoy."""
        if not self.si():
            return []
        recetas = [r for r in agroindustria.RECETAS if isinstance(r, dict) and r.get("id")]
        if not recetas:
            return []
        rng = random.Random(int(self.p.dia) * 7919)
        n = max(1, min(AJ.entero("platos_dia"), len(recetas)))
        return rng.sample(recetas, n)

    def vendidos_hoy(self):
        st = self.st()
        return int(st.vendidos or 0) if int(st.dia) == int(self.p.dia) else 0

    def raciones_restantes(self):
        return max(0, AJ.entero("raciones_dia") - self.vendidos_hoy())

    def precio_racion(self, r):
        base = float(r.get("precio", 1.0) or 1.0)
        return max(1, int(round(base * (1 + AJ("recargo_pct") / 100.0))))

    def servir(self, rid, n=1):
        p = self.p
        if not self.si():
            return 0
        r = agroindustria.receta(rid)
        if r is None or r not in self.platos_hoy():
            return 0
        quedan = self.raciones_restantes()
        if quedan <= 0:
            p.decir(AJ.frase("frases_tope"), True)
            return 0
        n = min(int(n), quedan, self._stock(rid))
        if n <= 0:
            p.decir(AJ.frase("frases_sin_platos"), True)
            return 0
        prod = p.j.agroindustria.producto or {}
        prod[rid] = int(prod.get(rid, 0) or 0) - n
        if prod[rid] <= 0:
            prod.pop(rid, None)
        st = self.st()
        if int(st.dia) != int(p.dia):
            st.dia, st.vendidos = int(p.dia), 0
        st.vendidos = int(st.vendidos or 0) + n
        precio = self.precio_racion(r)
        importe = n * precio
        horas = float(AJ("servir_horas") or 0)
        if horas > 0:
            p.pasar_horas(horas)
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("raciones", n)
        self._stat("euros", importe)
        lista = ", ".join(tr("{n} × {nombre}").format(n=n, nombre=str(r.get("nombre", rid))) for _ in [0])
        p.decir(AJ.frase("frases_servir", n=n, lista=lista, euros=euros(importe)), True)
        return importe

    def estado_txt(self):
        rest = self.raciones_restantes()
        platos = ", ".join(str(r.get("nombre", r["id"])) for r in self.platos_hoy()) or AJ.frase("frases_sin_platos")
        return tr("Menú de hoy: {platos}. Raciones que puedes servir: {rest}.").format(platos=platos, rest=rest)

    def menu(self):
        p, app = self.p, self.p.app
        m = None

        def ops():
            res = [Opcion(self.estado_txt(), lambda: None, ayuda=tr("Los platos que pide el local hoy y las raciones que faltan."))]
            for r in self.platos_hoy():
                n = self._stock(r["id"])
                etiqueta = tr("{nombre}: {precio} por ración (tienes {n})").format(
                    nombre=str(r.get("nombre", r["id"])), precio=euros(self.precio_racion(r)), n=n)
                if n > 0 and self.raciones_restantes() > 0:
                    res.append(Opcion(etiqueta, lambda r=r: self.servir(r["id"], 1), callado=True,
                                      ayuda=tr("Sirve una ración desde tu obrador y cobra el precio del día.")))
                else:
                    res.append(Opcion(etiqueta, lambda r=r: self.servir(r["id"], 1), callado=True,
                                      ayuda=AJ.frase("frases_tope") if self.raciones_restantes() <= 0 else AJ.frase("frases_sin_platos")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return res
        m = Menu(app, tr("Menú del día del restaurante"), ops)
        app.abrir(m)
        return m

    def opciones_lugar(self, l):
        if not self.si() or l is None or getattr(l, "tipo", "") not in ("bar", "restaurante"):
            return []
        return [Opcion(tr("Menú del día del restaurante"), self.menu,
                       ayuda=tr("Ofrece hoy tus platos del obrador al bar: precio de carta y tope diario de raciones."))]


def opciones(si_no):
    return [si_no("menu_diario", tr("El menú diario del restaurante"),
                  tr("Con sí, que es lo de serie, en el bar puedes servir raciones de tus platos del obrador con demanda diaria y mejor precio. Con no, no aparece."))]
