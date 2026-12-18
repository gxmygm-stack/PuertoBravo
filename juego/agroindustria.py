"""Agroindustria del campo: obrador, productos elaborados y puesto de mercado (1.8.8).

- Compra cosecha en crudo (trigo, aceituna, uva, fruta y leche) en el mercado de la cooperativa.
- Elabora en el obrador: harina, aceite, vino, mermelada, queso y mantequilla. Cada lote lleva horas y gasta crudo.
- Vende en el puesto de mercado: la demanda diaria y el precio dependen del nivel del puesto; lo que sobra se puede
  vender a un mayorista peor pagado o guardar para mañana.
- Subir el obrador aumenta la producción por lote; subir el puesto aumenta la demanda diaria y el porcentaje del precio.
- Todo el dinero de la venta pasa por contenido.ingreso(p, "negocios", ...) y respeta la capacidad «negocios» en
  servidores; sin conexión funciona igual que siempre. Se apaga con la opción «Agroindustria del campo».
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

# Crudos: lo que se compra y su precio por kilo.
CRUDOS = (
    {"id": "trigo", "precio": 0.45},
    {"id": "aceituna", "precio": 0.70},
    {"id": "uva", "precio": 0.60},
    {"id": "fruta", "precio": 0.50},
    {"id": "leche", "precio": 0.55},
)

# Recetas del obrador: crudo que gasta, unidades que salen y horas que lleva.
RECETAS = (
    {"id": "harina", "crudo": "trigo", "cant": 12, "sale": 8, "horas": 2, "precio": 1.6},
    {"id": "aceite", "crudo": "aceituna", "cant": 14, "sale": 5, "horas": 3, "precio": 3.4},
    {"id": "vino", "crudo": "uva", "cant": 16, "sale": 6, "horas": 4, "precio": 3.0},
    {"id": "mermelada", "crudo": "fruta", "cant": 10, "sale": 6, "horas": 2, "precio": 2.4},
    {"id": "queso", "crudo": "leche", "cant": 12, "sale": 5, "horas": 3, "precio": 3.8},
    {"id": "mantequilla", "crudo": "leche", "cant": 14, "sale": 6, "horas": 2, "precio": 3.1},
)

LOTE = 10                                   # kilos por compra de crudo
OBRADOR_COSTE = (700, 1800, 4000)           # subir al nivel 1, 2 y 3
PUESTO_COSTE = (600, 1500, 3200)            # subir al nivel 1, 2 y 3
FACTOR_PUESTO = (0.65, 0.80, 0.92, 1.0)     # porcentaje del precio base según el nivel del puesto
DEMANDA_PUESTO = (4, 18, 26, 36)            # unidades que compra el mercado al día según el nivel


def nom_crudo(cid):
    return {"trigo": tr("trigo"), "aceituna": tr("aceituna"), "uva": tr("uva"),
            "fruta": tr("fruta"), "leche": tr("leche")}.get(cid, cid)


def nom_prod(pid):
    return {"harina": tr("harina"), "aceite": tr("aceite"), "vino": tr("vino"),
            "mermelada": tr("mermelada"), "queso": tr("queso"), "mantequilla": tr("mantequilla")}.get(pid, pid)


def _receta(rid):
    return next((r for r in RECETAS if r["id"] == rid), None)


@registrar
class Agroindustria(Subsistema):
    nombre = "agroindustria"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["agroindustria"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "agroindustria")

    def st(self):
        return self.j.agroindustria

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10103 + int(self.p.reloj) * 41 + int(sal))

    def _horas(self, h):
        if hasattr(self.p, "pasar_horas"):
            self.p.pasar_horas(float(h))

    def _abrir_puesto(self):
        st = self.st()
        if int(st.ultimo_dia) != int(self.p.dia):
            st.ultimo_dia = int(self.p.dia)
            st.vendido_hoy = 0

    # ------------------------------------------------------------------ compras y mejoras
    def comprar_crudo(self, cid, lotes=1):
        if not self.si():
            return ""
        c = next((x for x in CRUDOS if x["id"] == cid), None)
        if c is None:
            return ""
        coste = c["precio"] * LOTE * int(lotes)
        if not self.p.pagar(coste):
            return ""
        st = self.st()
        crudo = dict(st.crudo or {})
        crudo[cid] = int(crudo.get(cid, 0) or 0) + LOTE * int(lotes)
        st.crudo = crudo
        return tr("Compras {kg} kilos de {nombre} por {euros}.").format(
            kg=LOTE * int(lotes), nombre=nom_crudo(cid), euros=round(coste, 2))

    def mejorar_obrador(self):
        if not self.si():
            return ""
        st = self.st()
        nivel = int(st.obrador or 0)
        if nivel >= len(OBRADOR_COSTE):
            return tr("El obrador ya está en el nivel máximo.")
        coste = OBRADOR_COSTE[nivel]
        if not self.p.pagar(coste):
            return ""
        st.obrador = nivel + 1
        return tr("El obrador sube al nivel {n}: cada lote da más producto por el mismo crudo.").format(n=nivel + 1)

    def mejorar_puesto(self):
        if not self.si():
            return ""
        st = self.st()
        nivel = int(st.puesto or 0)
        if nivel >= len(PUESTO_COSTE):
            return tr("El puesto de mercado ya está en el nivel máximo.")
        coste = PUESTO_COSTE[nivel]
        if not self.p.pagar(coste):
            return ""
        st.puesto = nivel + 1
        return tr("El puesto sube al nivel {n}: el mercado te compra más unidades al día y a mejor precio.").format(n=nivel + 1)

    # ------------------------------------------------------------------ elaboración
    def unidades_lote(self, receta):
        nivel = max(0, min(len(OBRADOR_COSTE), int(self.st().obrador or 0)))
        return int(receta["sale"]) + (int(receta["sale"]) * nivel) // 4

    def elaborar(self, rid):
        if not self.si():
            return ""
        r = _receta(rid)
        if r is None:
            return ""
        st = self.st()
        crudo = dict(st.crudo or {})
        if int(crudo.get(r["crudo"], 0) or 0) < int(r["cant"]):
            return tr("No tienes bastante {nombre}: hacen falta {n} kilos.").format(
                nombre=nom_crudo(r["crudo"]), n=int(r["cant"]))
        horas = max(1, int(r["horas"]) - max(0, int(st.obrador or 0)) // 2)
        self._horas(horas)
        crudo[r["crudo"]] = int(crudo[r["crudo"]] or 0) - int(r["cant"])
        prod = dict(st.producto or {})
        salen = self.unidades_lote(r)
        prod[rid] = int(prod.get(rid, 0) or 0) + salen
        st.crudo = crudo
        st.producto = prod
        st.elaboraciones = int(st.elaboraciones or 0) + 1
        self.p.son("saco_cargar", cat="interfaz") if hasattr(self.p, "son") else None
        return tr("Elaboras {n} de {producto} en {h} horas.").format(
            n=salen, producto=nom_prod(rid), h=horas)

    # ------------------------------------------------------------------ venta
    def precio_hoy(self, pid):
        r = _receta(pid)
        if r is None:
            return 0.0
        st = self.st()
        nivel_p = max(0, min(len(FACTOR_PUESTO) - 1, int(st.puesto or 0)))
        variacion = 0.9 + self._ruido(100 + RECETAS.index(r)).random() * 0.2
        nivel_o = max(0, min(len(OBRADOR_COSTE), int(st.obrador or 0)))
        return round(float(r["precio"]) * FACTOR_PUESTO[nivel_p] * variacion * (1.0 + 0.03 * nivel_o), 2)

    def demanda_hoy(self):
        st = self.st()
        self._abrir_puesto()
        nivel = max(0, min(len(DEMANDA_PUESTO) - 1, int(st.puesto or 0)))
        return max(0, DEMANDA_PUESTO[nivel] - int(st.vendido_hoy or 0))

    def vender(self, pid, n=1):
        if not self.si():
            return ""
        r = _receta(pid)
        if r is None:
            return ""
        st = self.st()
        prod = dict(st.producto or {})
        tengo = int(prod.get(pid, 0) or 0)
        cupo = self.demanda_hoy()
        if tengo <= 0:
            return tr("No tienes {producto} para vender.").format(producto=nom_prod(pid))
        if cupo <= 0:
            return tr("El puesto ya ha vendido todo lo que da de sí por hoy: vuelve mañana.")
        n = max(1, min(int(n), tengo, cupo))
        precio = self.precio_hoy(pid)
        total = round(precio * n, 2)
        prod[pid] = tengo - n
        st.producto = prod
        st.vendido_hoy = int(st.vendido_hoy or 0) + n
        st.total_ventas = int(st.total_ventas or 0) + n
        self.p.dar_dinero(total)
        contenido.ingreso(self.p, "negocios", total)
        return tr("Vendes {n} de {producto} a {precio} euros: {euros}.").format(
            n=n, producto=nom_prod(pid), precio=precio, euros=total)

    def vender_todo(self):
        if not self.si():
            return ""
        st = self.st()
        prod = dict(st.producto or {})
        partes, total, n_total = [], 0.0, 0
        for r in sorted(RECETAS, key=lambda x: -self.precio_hoy(x["id"])):
            pid = r["id"]
            tengo = int(prod.get(pid, 0) or 0)
            cupo = self.demanda_hoy()
            if tengo <= 0 or cupo <= 0:
                continue
            n = min(tengo, cupo)
            precio = self.precio_hoy(pid)
            cobrado = round(precio * n, 2)
            prod[pid] = tengo - n
            st.vendido_hoy = int(st.vendido_hoy or 0) + n
            st.total_ventas = int(st.total_ventas or 0) + n
            total += cobrado
            n_total += n
            partes.append(tr("{n} de {producto}").format(n=n, producto=nom_prod(pid)))
        if not partes:
            if int(st.vendido_hoy or 0) > 0 and sum(int(v or 0) for v in prod.values()) > 0:
                return tr("El puesto ya ha vendido todo lo que da de sí por hoy: vuelve mañana.")
            return tr("No tienes productos elaborados que vender.")
        st.producto = prod
        total = round(total, 2)
        self.p.dar_dinero(total)
        contenido.ingreso(self.p, "negocios", total)
        return tr("Vendes en el puesto: {partes}. Total: {euros}.").format(partes=", ".join(partes), euros=total)

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        nivel_p = int(st.puesto or 0)
        return tr("Obrador nivel {o}, puesto nivel {p}. Demanda de hoy: {d} unidades. Ventas totales: {v}.").format(
            o=int(st.obrador or 0), p=nivel_p, d=self.demanda_hoy(), v=int(st.total_ventas or 0))

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Agroindustria: obrador y puesto de mercado"), self.menu,
                        ayuda=tr("Comprar cosecha en crudo, elaborar harina, aceite, vino, mermelada, queso o mantequilla y venderlo en tu puesto."))]

    def menu(self):
        p, st = self.p, self.st()
        app = p.app

        def decir(fn):
            def f():
                t = fn()
                if t:
                    app.decir(t, True)
                m.refrescar(False)
            return f

        def submenu(titulo, crear):
            def abrir():
                def volver():
                    app.cerrar(sm)
                    m.refrescar(False)

                def hacer(fn):
                    def f():
                        t = fn()
                        if t:
                            app.decir(t, True)
                        volver()
                    return f
                sm = Menu(app, titulo, crear(volver, hacer) + [Opcion(tr("Volver"), volver)])
                app.abrir(sm)
            return abrir

        def comprar_ops(volver, hacer):
            return [Opcion(tr("{nombre}: {euros} los {kg} kilos").format(
                               nombre=nom_crudo(c["id"]), euros=round(c["precio"] * LOTE, 2), kg=LOTE),
                           hacer((lambda i=c["id"]: self.comprar_crudo(i, 1))),
                           ayuda=tr("Cosecha en crudo para el obrador. Se guarda en el almacén hasta que la elabores."))
                    for c in CRUDOS]

        def elaborar_ops(volver, hacer):
            ops = []
            for r in RECETAS:
                prod = int((st.producto or {}).get(r["id"], 0) or 0)
                ops.append(Opcion(tr("{producto}: gasta {n} kilos de {crudo}, salen {sale} en {horas} horas").format(
                                      producto=nom_prod(r["id"]), n=int(r["cant"]), crudo=nom_crudo(r["crudo"]),
                                      sale=self.unidades_lote(r), horas=max(1, int(r["horas"]) - max(0, int(st.obrador or 0)) // 2)),
                                  hacer((lambda i=r["id"]: self.elaborar(i))),
                                  ayuda=tr("Tienes {n} unidades guardadas.").format(n=prod) if prod else
                                  tr("Todavía no tienes {producto} guardado.").format(producto=nom_prod(r["id"]))))
            return ops

        def vender_ops(volver, hacer):
            ops = []
            for r in RECETAS:
                tengo = int((st.producto or {}).get(r["id"], 0) or 0)
                if tengo > 0:
                    ops.append(Opcion(tr("Vender un {producto} a {precio} euros").format(
                                          producto=nom_prod(r["id"]), precio=self.precio_hoy(r["id"])),
                                      hacer((lambda i=r["id"]: self.vender(i, 1))),
                                      ayuda=tr("Tienes {n} unidades. La demanda diaria del puesto es de {d} unidades.").format(
                                          n=tengo, d=DEMANDA_PUESTO[max(0, min(len(DEMANDA_PUESTO) - 1, int(st.puesto or 0)))])))
            return ops

        def ops():
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo van el obrador, el puesto y las ventas."))]
            lista.append(Opcion(tr("Comprar cosecha en crudo"), submenu(tr("¿Qué compras?"), comprar_ops),
                                ayuda=tr("Trigo, aceituna, uva, fruta y leche para el obrador.")))
            lista.append(Opcion(tr("Elaborar en el obrador"), submenu(tr("¿Qué elaboras?"), elaborar_ops),
                                ayuda=tr("Cada lote gasta crudo y lleva horas. Cuanto mejor el obrador, más producto sale.")))
            if any(int(v or 0) > 0 for v in (st.producto or {}).values()):
                lista.append(Opcion(tr("Vender un producto en el puesto"), submenu(tr("¿Qué vendes?"), vender_ops),
                                    ayuda=tr("El puesto compra hoy hasta {d} unidades por el porcentaje del nivel del puesto.").format(
                                        d=self.demanda_hoy())))
                lista.append(Opcion(tr("Vender todo lo que quepa en el puesto"), decir(self.vender_todo),
                                    ayuda=tr("Vende primero lo más caro hasta agotar la demanda diaria.")))
            coste_o = OBRADOR_COSTE[int(st.obrador or 0)] if int(st.obrador or 0) < len(OBRADOR_COSTE) else 0
            if coste_o:
                lista.append(Opcion(tr("Mejorar el obrador: {euros}").format(euros=coste_o),
                                    decir(self.mejorar_obrador),
                                    ayuda=tr("Sube la producción de cada lote y acorta las horas de elaboración.")))
            coste_p = PUESTO_COSTE[int(st.puesto or 0)] if int(st.puesto or 0) < len(PUESTO_COSTE) else 0
            if coste_p:
                lista.append(Opcion(tr("Mejorar el puesto de mercado: {euros}").format(euros=coste_p),
                                    decir(self.mejorar_puesto),
                                    ayuda=tr("Más demanda diaria y mejor porcentaje del precio de venta.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Agroindustria: obrador y puesto de mercado"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("agroindustria", tr("Agroindustria del campo"),
                  tr("Con sí, que es lo de serie, en el móvil tienes un obrador para comprar cosecha en crudo, elaborar harina, aceite, vino, mermelada, queso y mantequilla, y un puesto de mercado con demanda diaria y mejor precio según su nivel. Con no, la opción desaparece."))]