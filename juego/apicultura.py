"""La apicultura: colmenas en la granja, miel y cera, sus elaborados, polinización y males de las abejas.

- En el menú de tu granja se compran colmenas (hasta el máximo del ajuste). Cada colmena da miel y cera; la cosecha se
  hace en primavera y en verano, pasados los días de espera de la última vez (lo que no se cosecha no se acumula más
  allá del tope de días). Si las abejas tienen varroa, la cosecha baja a la mitad y hay que tratarlas.
- Con la miel y la cera se elaboran velas de cera, jabón de miel y dulces de miel; todo se vende en la cooperativa
  desde el mismo menú, con la variación diaria de precios y el ingreso auditado por contenido.ingreso(..., "vida", ...).
- Las colmenas sanas polinizan el huerto y los frutales de la granja: suben un tanto por ciento los kilos que se cogen
  (huerto.py lo consulta en bono_polinizacion()).
- Cada día puede aparecer varroa o un robo de colmenas si el modo no es «tranquila». Tratar la varroa cuesta dinero y
  unas horas.
- Opción «La apicultura»: normal (con varroa y robos), tranquila (sin ellos) o no. En un servidor va con la vida diaria
  (contenido.py). Datos en evolucion.json (secciones «apicultura» y «recetas_apicultura»), con su esquema en el editor.
Subsistema p.sis.apicultura; estado en j.apicultura (estado_apicultura.py).
"""
import random

from . import contenido
from . import trabajos_mundo as TM
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("apicultura", {
    "precio_colmena": 120,       # lo que cuesta montar una colmena
    "colmenas_max": 12,          # colmenas que caben en la granja
    "miel_dia": 0.8,             # kilos de miel por colmena y día
    "cera_dia": 0.2,             # kilos de cera por colmena y día
    "precio_kg_miel": 8.0,       # precio base del kilo de miel
    "precio_kg_cera": 5.0,       # precio base del kilo de cera
    "dias_cosecha": 4,           # días que hay que esperar entre cosechas
    "dias_max": 12,              # días que se acumulan como mucho sin cosechar
    "precio_var": 8,             # cuánto cambia el precio de un día a otro, por ciento
    "vender_horas": 1.0,         # horas que lleva vender lo de la apicultura
    "tratamiento_precio": 60,    # lo que cuesta tratar la varroa
    "tratar_horas": 1.0,         # horas que lleva el tratamiento
    "varroa_pct": 2,             # probabilidad diaria de que aparezca la varroa (con colmenas sanas)
    "robo_pct": 1,               # probabilidad diaria de que roben una colmena
    "bono_por_colmena": 2,       # polinización que da cada colmena sana, por ciento
    "bono_max": 20,              # polinización máxima, por ciento
}, {
    "frases_sin_colmenas": ["No tienes colmenas: monta la primera en el menú de tu granja."],
    "frases_fuera_temporada": ["Las abejas no dan miel que cosechar ahora: la cosecha es en primavera y en verano."],
    "frases_espera": ["Las colmenas todavía no están listas: faltan {dias} días para cosechar."],
    "frases_cosecha": ["Recoges {miel} kilos de miel y {cera} kilos de cera de tus {n} colmenas."],
    "frases_comprada": ["Montas una colmena en la granja: ya tienes {n}. Te ha costado {euros}."],
    "frases_max": ["En la granja no caben más colmenas."],
    "frases_varroa": ["Ves abejas con las alas torcidas en las piqueras: tus colmenas tienen varroa y darán menos miel hasta que las trates."],
    "frases_robo": ["Por la noche alguien ha cargado una colmena en un vehículo. Ahora tienes {n}."],
    "frases_sana": ["Tus colmenas están sanas: no hay varroa que tratar."],
    "frases_tratada": ["Tratas las colmenas contra la varroa: {euros} y unas horas de trabajo. Vuelven a producir a pleno rendimiento."],
    "frases_sin_entrada": ["Te falta {entrada}: hacen falta {cantidad} y tienes {hay}."],
    "frases_elaborar": ["Elaboras {salida}: gastas {cantidad} de {entrada}."],
    "frases_venta": ["La cooperativa te compra lo de las colmenas: {lista}. Te paga {euros}."],
    "frases_nada_vender": ["No tienes nada de las colmenas para vender."],
})

def recetas_de(datos):
    """Las recetas de la apicultura que traen los datos de la partida (y los mods)."""
    return [dict(x) for x in (datos.get("recetas_apicultura") or []) if isinstance(x, dict) and x.get("id") and x.get("entrada")]


def _unidades(r):
    return str(r.get("unidades") or tr("unidades"))


@registrar
class Apicultura(Subsistema):
    nombre = "apicultura"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def modo(self):
        m = self.p.cfg["apicultura"]
        return m if m in ("normal", "tranquila", "no") else "normal"

    def si(self):
        p = self.p
        return (self.modo() != "no" and bool(p.cfg["granja"]) and bool(p.j.mundo_vida.granja)
                and contenido.permite(p, "apicultura"))

    def st(self):
        return self.p.j.apicultura

    def recetas(self):
        return recetas_de(self.p.datos)

    def receta(self, ident):
        return next((x for x in self.recetas() if x.get("id") == ident), None)

    def _nombre_entrada(self, ident):
        if ident == "miel":
            return tr("miel")
        if ident == "cera":
            return tr("cera")
        r = self.receta(ident)
        return str(r.get("nombre", ident)) if r else str(ident)

    def _stat(self, que, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[que] = int(st.stats.get(que, 0) or 0) + int(n)

    def bono_polinizacion(self):
        """Por ciento que suben las cosechas del huerto y de los frutales con las colmenas sanas."""
        if not self.si() or self.modo() == "no":
            return 0.0
        st = self.st()
        n = max(0, int(st.colmenas or 0))
        if n <= 0:
            return 0.0
        est = TM.estacion(self.p)
        if est not in ("primavera", "verano"):
            return 0.0
        bono = n * AJ("bono_por_colmena") * (0.5 if st.enfermas else 1.0)
        return round(min(float(AJ("bono_max")), float(bono)), 2)

    # ------------------------------------------------------------------ colmenas
    def comprar_colmena(self):
        p, st = self.p, self.st()
        if not self.si():
            return 0
        if int(st.colmenas or 0) >= AJ.entero("colmenas_max"):
            p.decir(AJ.frase("frases_max"), True)
            return 0
        precio = AJ.entero("precio_colmena")
        if not p.pagar(precio):
            return 0
        st.colmenas = int(st.colmenas or 0) + 1
        if not st.ultima or int(st.ultima) < 0:
            st.ultima = int(p.dia)
        self._stat("colmenas")
        p.son("martillo", cat="interfaz")
        p.decir(AJ.frase("frases_comprada", n=st.colmenas, euros=euros(precio)), True)
        return 1

    def dias_para_cosecha(self):
        st = self.st()
        if int(st.colmenas or 0) <= 0:
            return 0
        return max(0, int(AJ.entero("dias_cosecha")) - (int(self.p.dia) - int(st.ultima or -9999)))

    def recolectar(self):
        p, st = self.p, self.st()
        if not self.si():
            return 0.0
        n = max(0, int(st.colmenas or 0))
        if n <= 0:
            p.decir(AJ.frase("frases_sin_colmenas"), True)
            return 0.0
        if TM.estacion(p) not in ("primavera", "verano"):
            p.decir(AJ.frase("frases_fuera_temporada"), True)
            return 0.0
        falta = self.dias_para_cosecha()
        if falta > 0:
            p.decir(AJ.frase("frases_espera", dias=falta), True)
            return 0.0
        dias = max(1, min(int(AJ.entero("dias_max")), int(p.dia) - int(st.ultima or p.dia)))
        if not st.ultima or int(st.ultima) < 0:
            dias = int(AJ.entero("dias_cosecha"))
        factor = 0.5 if st.enfermas else 1.0
        miel = round(n * float(AJ("miel_dia")) * dias * factor, 2)
        cera = round(n * float(AJ("cera_dia")) * dias * factor, 2)
        if miel <= 0 and cera <= 0:
            return 0.0
        st.miel = round(float(st.miel or 0) + miel, 2)
        st.cera = round(float(st.cera or 0) + cera, 2)
        st.ultima = int(p.dia)
        p.pasar_horas(0.5)
        self._stat("miel", int(round(miel * 10)))
        self._stat("cera", int(round(cera * 10)))
        p.decir(AJ.frase("frases_cosecha", miel=miel, cera=cera, n=n), True)
        return miel

    def tratar_varroa(self):
        p, st = self.p, self.st()
        if not self.si():
            return 0
        if not st.enfermas:
            p.decir(AJ.frase("frases_sana"), True)
            return 0
        precio = AJ.entero("tratamiento_precio")
        if not p.pagar(precio):
            return 0
        st.enfermas = False
        p.pasar_horas(AJ("tratar_horas"))
        self._stat("tratamientos")
        p.decir(AJ.frase("frases_tratada", euros=euros(precio)), True)
        return 1

    def _al_dia(self, dia=None):
        p, st = self.p, self.st()
        if not self.si() or self.modo() == "tranquila":
            return
        n = max(0, int(st.colmenas or 0))
        if n <= 0:
            return
        if not st.enfermas and random.random() * 100 < float(AJ("varroa_pct") or 0):
            st.enfermas = True
            self._stat("varroa")
            p.decir(AJ.frase("frases_varroa"), True)
        if n > 0 and random.random() * 100 < float(AJ("robo_pct") or 0):
            st.colmenas = n - 1
            self._stat("robos")
            p.decir(AJ.frase("frases_robo", n=st.colmenas), True)

    # ------------------------------------------------------------------ elaborar y vender
    def _hay(self, ident):
        st = self.st()
        if ident == "miel":
            return float(st.miel or 0)
        if ident == "cera":
            return float(st.cera or 0)
        return float((st.productos or {}).get(ident, 0) or 0)

    def _gastar(self, ident, kg):
        kg = float(kg or 0)
        st = self.st()
        if ident in ("miel", "cera"):
            hay = float(getattr(st, ident) or 0)
            toma = min(kg, hay)
            if toma > 0:
                setattr(st, ident, round(hay - toma, 2))
            return toma
        hay = int((st.productos or {}).get(ident, 0) or 0)
        toma = min(int(round(kg)), hay)
        if toma > 0:
            if not isinstance(st.productos, dict):
                st.productos = {}
            st.productos[ident] = hay - toma
            if st.productos[ident] <= 0:
                st.productos.pop(ident, None)
        return float(toma)

    def elaborar(self, r):
        p, st = self.p, self.st()
        if not self.si() or not isinstance(r, dict):
            return 0
        r = self.receta(r.get("id")) or r
        cantidad = float(r.get("kg", 0) or 0)
        hay = self._hay(r["entrada"])
        if hay + 1e-9 < cantidad:
            p.decir(AJ.frase("frases_sin_entrada", entrada=self._nombre_entrada(r["entrada"]), cantidad=cantidad, hay=hay), True)
            return 0
        coste = float(r.get("coste", 0) or 0)
        if coste > 0 and not p.pagar(coste):
            return 0
        self._gastar(r["entrada"], cantidad)
        sale = max(1, int(r.get("sale", 1) or 1))
        if not isinstance(st.productos, dict):
            st.productos = {}
        st.productos[r["id"]] = int(st.productos.get(r["id"], 0) or 0) + sale
        horas = float(r.get("horas", 0) or 0)
        if horas > 0:
            p.pasar_horas(horas)
        self._stat("elaborado", sale)
        p.decir(AJ.frase("frases_elaborar", salida=str(r.get("nombre", r["id"])), cantidad=cantidad,
                         entrada=self._nombre_entrada(r["entrada"])), True)
        return sale

    def _factor(self, clave):
        return 1.0 + random.Random(int(self.p.dia) * 10111 + sum(ord(x) for x in str(clave))).uniform(-1, 1) * AJ("precio_var") / 100.0

    def valor(self):
        st = self.st()
        total = 0.0
        total += float(st.miel or 0) * AJ("precio_kg_miel") * self._factor("miel")
        total += float(st.cera or 0) * AJ("precio_kg_cera") * self._factor("cera")
        for r in self.recetas():
            n = int((st.productos or {}).get(r["id"], 0) or 0)
            if n > 0:
                total += n * float(r.get("precio", 0) or 0) * self._factor(r["id"])
        return int(round(total))

    def vender(self):
        p, st = self.p, self.st()
        if not self.si():
            return 0
        piezas, total = [], 0.0
        miel = float(st.miel or 0)
        cera = float(st.cera or 0)
        if miel > 0:
            total += miel * AJ("precio_kg_miel") * self._factor("miel")
            piezas.append(f"{miel:g} kg de {tr('miel')}")
        if cera > 0:
            total += cera * AJ("precio_kg_cera") * self._factor("cera")
            piezas.append(f"{cera:g} kg de {tr('cera')}")
        for r in self.recetas():
            n = int((st.productos or {}).get(r["id"], 0) or 0)
            if n > 0:
                total += n * float(r.get("precio", 0) or 0) * self._factor(r["id"])
                piezas.append(f"{n} {_unidades(r)}")
        if not piezas:
            p.decir(AJ.frase("frases_nada_vender"), True)
            return 0
        st.miel, st.cera = 0.0, 0.0
        st.productos = {k: v for k, v in (st.productos or {}).items() if self.receta(k) is None}
        importe = max(1, int(round(total)))
        horas = float(AJ("vender_horas") or 0)
        if horas > 0:
            p.pasar_horas(horas)
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("vendido", len(piezas))
        self._stat("euros", importe)
        p.decir(AJ.frase("frases_venta", lista=", ".join(piezas), euros=euros(importe)), True)
        return importe

    # ------------------------------------------------------------------ menús
    def opciones_granja(self, Opcion_, refrescar=None):
        if not self.si():
            return []
        st = self.st()
        n = int(st.colmenas or 0)
        etiqueta = (tr("Las colmenas: {n} colmenas").format(n=n) if n > 0
                    else tr("Montar colmenas: {euros} cada una").format(euros=euros(AJ.entero("precio_colmena"))))
        return [Opcion_(lambda: etiqueta, lambda: self._menu(refrescar), callado=True,
                        ayuda=tr("Colmenas de la granja: miel, cera, velas y jabón; las abejas sanas polinizan el huerto y los frutales."))]

    def _menu(self, refrescar=None):
        p, app, st = self.p, self.p.app, self.st()
        m = None

        def hacer(fn, *args):
            res = fn(*args)
            if m is not None:
                m.refrescar(False)
            if refrescar is not None:
                refrescar()
            return res

        def ops():
            res = []
            n = int(st.colmenas or 0)
            res.append(Opcion(lambda: tr("Colmenas: {n} de {max}").format(n=n, max=AJ.entero("colmenas_max")),
                              ayuda=tr("Cada colmena da miel y cera en primavera y en verano. Las sanas polinizan el huerto y los frutales.")))
            if n < AJ.entero("colmenas_max"):
                res.append(Opcion(tr("Montar una colmena: {euros}").format(euros=euros(AJ.entero("precio_colmena"))),
                                  lambda: hacer(self.comprar_colmena), callado=True,
                                  ayuda=tr("Compra una colmena y colócala en la granja.")))
            if n > 0:
                falta = self.dias_para_cosecha()
                if falta > 0:
                    res.append(Opcion(tr("Cosechar miel y cera · faltan {dias} días").format(dias=falta),
                                      ayuda=tr("La cosecha se hace en primavera y en verano, pasados unos días desde la última.")))
                else:
                    res.append(Opcion(tr("Cosechar la miel y la cera"), lambda: hacer(self.recolectar), callado=True,
                                      ayuda=tr("Recoge lo que han dado las colmenas desde la última cosecha.")))
                if st.enfermas:
                    res.append(Opcion(tr("Tratar la varroa: {euros}").format(euros=euros(AJ.entero("tratamiento_precio"))),
                                      lambda: hacer(self.tratar_varroa), callado=True,
                                      ayuda=tr("Las colmenas enfermas dan la mitad de miel y cera hasta que las trates.")))
            for r in self.recetas():
                nombre = str(r.get("nombre", r["id"]))
                entrada = self._nombre_entrada(r["entrada"])
                etiqueta = tr("{nombre}: {kg} de {entrada}").format(nombre=nombre, kg=r.get("kg", 0), entrada=entrada)
                hay = self._hay(r["entrada"])
                if hay + 1e-9 >= float(r.get("kg", 0) or 0):
                    res.append(Opcion(etiqueta, lambda r=r: hacer(self.elaborar, r), callado=True,
                                      ayuda=tr("Salen {sale} {unidades}.").format(sale=r.get("sale", 1), unidades=_unidades(r))))
                else:
                    falta = tr("Te falta {falta} de {entrada}.").format(falta=round(float(r.get("kg", 0) or 0) - hay, 2), entrada=entrada)
                    res.append(Opcion(etiqueta + " · " + falta, lambda: None, ayuda=falta))
            if self.valor() > 0:
                res.append(Opcion(tr("Vender lo de las colmenas: {euros}").format(euros=euros(self.valor())),
                                  lambda: hacer(self.vender), callado=True,
                                  ayuda=tr("La cooperativa compra la miel, la cera y lo elaborado al precio del día.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a Tu granja.")))
            return res

        m = Menu(app, tr("Las colmenas y la apicultura"), ops)
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    return [lista_p("apicultura", tr("La apicultura"), {"normal": tr("normal"), "tranquila": tr("sin plagas ni robos"), "no": tr("no")},
                    tr("Colmenas en tu granja: dan miel y cera, y con ellas se hacen velas, jabón y dulces. Las colmenas sanas polinizan el huerto y los frutales y suben sus cosechas. "
                       "Con normal, que es lo de serie, puede aparecer la varroa o robar una colmena; con tranquila no pasa; con no, no hay colmenas. En un servidor, si tiene la vida diaria."))]