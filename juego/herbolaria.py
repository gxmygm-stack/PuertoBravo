"""La herboristería del campo: jardín medicinal, hierbas secas, preparados y remedio veterinario.

- En «Tu granja» aparece «Jardín medicinal y herboristería»: se siembran plantas medicinales en los bancales del
  jardín, crecen con los días y se cosechan en fresco. Después se secan (dos kilos frescos dan uno seco) y se elaboran
  infusiones, jarabes, pomadas, tinturas y dosis de remedio veterinario.
- Lo elaborado se vende en la cooperativa desde el mismo menú; el ingreso pasa por contenido.ingreso(..., "vida", ...).
- El remedio veterinario también sirve en la granja: con un animal enfermo o un brote, gastar una dosis cura el ganado
  sin pagar al veterinario, pero los animales tratados quedan unos días en periodo de retirada (ganaderia.py): mientras
  dure, no se vende lo que dan ni se les sacrifica.
- Los números, las plantas y las recetas están en evolucion.json (secciones «herbolaria», «plantas_medicinales» y
  «recetas_herbolaria»), con su esquema en el editor. Subsistema p.sis.herbolaria; estado en j.herbolaria
  (estado_herbolaria.py).
"""
import random

from . import contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("herbolaria", {
    "secar_horas": 1.0,           # horas por tanda de secado
    "precio_var": 8,              # cuánto cambia el precio de un día a otro, por ciento
    "parcelas_max": 6,            # bancales del jardín medicinal
    "secar_ratio": 2.0,           # kilos frescos por cada kilo seco
    "caduca_dias": 180, "farmacia_extra_pct": 20, "farmacia_horas": 0.5,
}, {
    "frases_caducado": ["Se han caducado {n} preparados de {nombre}. Ya no sirven."],
    "frases_sin_enfermedad": ["Ahora mismo no tienes nada que tratar."],
    "frases_no_sirve": ["{remedio} no sirve para {enfermedad}."],
    "frases_sin_unidades": ["No te queda {remedio} en el almacén."],
    "frases_tratar": ["Tomas {remedio}. Te encuentras algo mejor: {enfermedad} se irá antes."],
    "frases_farmacia": ["La farmacia se lleva tus preparados naturales: {lista}. Te paga {euros}."],
    "frases_sembrar": ["Siembras {planta} en el jardín medicinal: tarda {dias} días."],
    "frases_sin_parcela": ["No quedan bancales libres en el jardín medicinal."],
    "frases_sin_dinero": ["No te llega para la semilla de {planta}."],
    "frases_nada_listo": ["Todavía no hay nada listo para cosechar."],
    "frases_cosechar": ["Cosechas {kilos} kilos de {planta} fresca."],
    "frases_secar": ["Secas {kilos} kilos de {planta}: quedan {seca} kilos de hierba seca."],
    "frases_nada_que_secar": ["No tienes bastante {planta} fresca para secar."],
    "frases_sin_hierba": ["Te falta {planta}: hacen falta {cantidad} kilos secos y tienes {hay}."],
    "frases_elaborar": ["Elaboras {salida}: gastas {cantidad} kilos de {planta} seca."],
    "frases_venta": ["La cooperativa se lleva tus preparados: {lista}. Te paga {euros}."],
    "frases_nada_vender": ["No tienes preparados para vender."],
    "frases_sin_remedio": ["No tienes ninguna dosis de remedio veterinario: prepáralo en la herboristería."],
    "frases_ganado_sano": ["No hay animales enfermos que tratar."],
    "frases_remedio_ganado": ["Les das el remedio veterinario a tus animales: {resultado} Quedan unos días en periodo de retirada."],
})

REMEDIOS_NATURALES = {
    "resfriado": ["jarabe_tos", "infusion_salvia"],
    "quemadura": ["pomada_calendula", "gel_aloe"],
    "resaca": ["infusion_valeriana", "infusion"],
    "intoxicacion": ["jarabe_hinojo", "infusion"],
}

PLANTAS = []       # las de los datos, en orden
RECETAS = []       # las de los datos, en orden


def configurar(datos):
    """Lee las plantas y las recetas de los datos (la llama mundo.py)."""
    PLANTAS[:] = [x for x in (datos.get("plantas_medicinales") or []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    RECETAS[:] = [x for x in (datos.get("recetas_herbolaria") or []) if isinstance(x, dict) and x.get("id") and x.get("planta")]


def planta(ident):
    return next((x for x in PLANTAS if x.get("id") == ident), None)


def receta(ident):
    return next((r for r in RECETAS if r.get("id") == ident), None)


def _nombre_planta(ident):
    x = planta(ident)
    return str(x.get("nombre", ident)) if x else str(ident)


@registrar
class Herbolaria(Subsistema):
    nombre = "herbolaria"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def st(self):
        return self.p.j.herbolaria

    def si(self):
        return bool(self.p.cfg["herbolaria"]) and bool(self.p.cfg["granja"]) and bool(self.p.j.mundo_vida.granja) \
            and contenido.permite(self.p, "herbolaria")

    def _stat(self, que, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[que] = int(st.stats.get(que, 0) or 0) + int(n)

    def _al_dia(self, dia=None, **kw):
        if not self.si():
            return
        st = self.st()
        if not isinstance(st.parcelas, list):
            st.parcelas = []
        for parcela in st.parcelas:
            if isinstance(parcela, dict):
                parcela["dias"] = max(0, int(parcela.get("dias", 0) or 0) - 1)
        self._caducar(int(self.p.dia if dia is None else dia))

    def _caducar(self, dia):
        st = self.st()
        if not isinstance(st.caduca, dict):
            st.caduca = {}
        if not isinstance(st.productos, dict):
            st.productos = {}
        dias = int(AJ("caduca_dias") or 0)
        if dias <= 0:
            return
        for rid, hasta in list(st.caduca.items()):
            if dia <= int(hasta or 0):
                continue
            n = int(st.productos.pop(rid, 0) or 0)
            st.caduca.pop(rid, None)
            if n > 0:
                self._stat("caducado", n)
                r = receta(rid) or {}
                self.p.decir(AJ.frase("frases_caducado", n=n, nombre=str(r.get("nombre", rid))), True)

    # ------------------------------------------------------------------ el jardín
    def libres(self):
        st = self.st()
        return max(0, AJ.entero("parcelas_max") - len(st.parcelas or []))

    def listas(self):
        return [x for x in (self.st().parcelas or []) if isinstance(x, dict) and int(x.get("dias", 1) or 0) <= 0]

    def sembrar(self, x):
        p = self.p
        if not self.si() or not isinstance(x, dict):
            return False
        if self.libres() <= 0:
            p.decir(AJ.frase("frases_sin_parcela"), True)
            return False
        coste = float(x.get("semilla", 0) or 0)
        if coste > 0 and not p.pagar(coste):
            p.decir(AJ.frase("frases_sin_dinero", planta=x.get("nombre", x["id"])), True)
            return False
        st = self.st()
        if not isinstance(st.parcelas, list):
            st.parcelas = []
        st.parcelas.append({"planta": x["id"], "dias": max(1, int(x.get("dias", 1) or 1))})
        self._stat("sembrado")
        p.decir(AJ.frase("frases_sembrar", planta=x.get("nombre", x["id"]), dias=x.get("dias", 1)), True)
        return True

    def cosechar(self):
        p = self.p
        if not self.si():
            return 0
        st = self.st()
        listas = self.listas()
        if not listas:
            p.decir(AJ.frase("frases_nada_listo"), True)
            return 0.0
        if not isinstance(st.frescas, dict):
            st.frescas = {}
        total = 0.0
        por_planta = {}
        for parcela in listas:
            ident = parcela.get("planta")
            x = planta(ident)
            if x is None:
                st.parcelas.remove(parcela)
                continue
            kg = float(x.get("kg", 0) or 0)
            st.frescas[ident] = round(float(st.frescas.get(ident, 0) or 0) + kg, 2)
            por_planta[ident] = por_planta.get(ident, 0.0) + kg
            total += kg
            st.parcelas.remove(parcela)
        if total > 0:
            self._stat("cosechado", int(total))
            for ident, kg in por_planta.items():
                p.decir(AJ.frase("frases_cosechar", kilos=kg, planta=_nombre_planta(ident)), True)
        return total

    def secar(self, ident):
        p = self.p
        if not self.si():
            return 0.0
        st = self.st()
        if not isinstance(st.frescas, dict):
            st.frescas = {}
        if not isinstance(st.secas, dict):
            st.secas = {}
        ratio = max(1.0, float(AJ("secar_ratio") or 2.0))
        fresca = float(st.frescas.get(ident, 0) or 0)
        seca = int(fresca // ratio)
        if seca <= 0:
            p.decir(AJ.frase("frases_nada_que_secar", planta=_nombre_planta(ident)), True)
            return 0.0
        usada = seca * ratio
        st.frescas[ident] = round(fresca - usada, 2)
        if st.frescas[ident] <= 0:
            st.frescas.pop(ident, None)
        st.secas[ident] = round(float(st.secas.get(ident, 0) or 0) + seca, 2)
        horas = float(AJ("secar_horas") or 0)
        if horas > 0:
            p.pasar_horas(horas)
        self._stat("secado", seca)
        p.decir(AJ.frase("frases_secar", kilos=usada, planta=_nombre_planta(ident), seca=seca), True)
        return float(seca)

    # ------------------------------------------------------------------ los preparados
    def _hay_seco(self, r):
        return float((self.st().secas or {}).get(r.get("planta"), 0) or 0)

    def elaborar(self, r):
        p = self.p
        if not self.si() or not isinstance(r, dict):
            return 0
        r = receta(r.get("id")) or r
        cantidad = float(r.get("kg", 0) or 0)
        hay = self._hay_seco(r)
        if hay + 1e-9 < cantidad:
            p.decir(AJ.frase("frases_sin_hierba", planta=_nombre_planta(r.get("planta")), cantidad=cantidad, hay=hay), True)
            return 0
        coste = float(r.get("coste", 0) or 0)
        if coste > 0 and not p.pagar(coste):
            return 0
        st = self.st()
        st.secas[r["planta"]] = round(hay - cantidad, 2)
        if st.secas[r["planta"]] <= 0:
            st.secas.pop(r["planta"], None)
        sale = max(1, int(r.get("sale", 1) or 1))
        if not isinstance(st.productos, dict):
            st.productos = {}
        st.productos[r["id"]] = int(st.productos.get(r["id"], 0) or 0) + sale
        if not isinstance(st.caduca, dict):
            st.caduca = {}
        if int(AJ("caduca_dias") or 0) > 0:
            st.caduca[r["id"]] = int(p.dia) + int(AJ.entero("caduca_dias"))
        horas = float(r.get("horas", 0) or 0)
        if horas > 0:
            p.pasar_horas(horas)
        self._stat("elaborado", sale)
        nombre = str(r.get("nombre", r["id"]))
        p.decir(AJ.frase("frases_elaborar", salida=nombre, cantidad=cantidad, planta=_nombre_planta(r.get("planta"))), True)
        return sale

    def _precio(self, r, n=1):
        rid = str(r.get("id") or "")
        factor = 1.0 + random.Random(int(self.p.dia) * 10007 + sum(ord(x) for x in rid)).uniform(-1, 1) * AJ("precio_var") / 100.0
        return float(r.get("precio", 0) or 0) * int(n) * factor

    def existencias(self, rid):
        return max(0, int((self.st().productos or {}).get(rid, 0) or 0)) if self.si() else 0

    def total(self):
        return sum(self.existencias(r["id"]) for r in RECETAS)

    def valor(self):
        return int(round(sum(self._precio(r, self.existencias(r["id"])) for r in RECETAS)))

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
            p.decir(AJ.frase("frases_nada_vender"), True)
            return 0
        st = self.st()
        st.productos = {k: v for k, v in (st.productos or {}).items() if receta(k) is None}
        st.caduca = {k: v for k, v in (st.caduca or {}).items() if k in (st.productos or {})}
        importe = max(1, int(round(total)))
        p.pasar_horas(1)
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("vendido", len(piezas))
        self._stat("euros", importe)
        p.decir(AJ.frase("frases_venta", lista=", ".join(piezas), euros=euros(importe)), True)
        return importe

    # ------------------------------------------------------------------ farmacia y salud
    def _gastar_uno(self, rid):
        st = self.st()
        n = int((st.productos or {}).get(rid, 0) or 0)
        if n <= 0:
            return False
        if n - 1 <= 0:
            st.productos.pop(rid, None)
            if isinstance(st.caduca, dict):
                st.caduca.pop(rid, None)
        else:
            st.productos[rid] = n - 1
        return True

    def remedios_para(self, ident):
        return [receta(rid) for rid in REMEDIOS_NATURALES.get(str(ident), []) if receta(rid) is not None and self.existencias(rid) > 0]

    def tratar_enfermedad(self, rid):
        p = self.p
        salud = p.sis.salud
        e = salud.actual() if salud.activo() else None
        if e is None:
            p.decir(AJ.frase("frases_sin_enfermedad"), True)
            return False
        r = receta(rid)
        if r is None or rid not in REMEDIOS_NATURALES.get(e["id"], []):
            p.decir(AJ.frase("frases_no_sirve", remedio=str(r.get("nombre", rid)) if r else rid, enfermedad=e["nombre"]), True)
            return False
        if not self._gastar_uno(rid):
            p.decir(AJ.frase("frases_sin_unidades", remedio=str(r.get("nombre", rid))), True)
            return False
        stv = salud.st()
        if stv.enferma and stv.enferma.get("id") == e["id"]:
            stv.enferma["hasta"] = min(int(stv.enferma["hasta"]), int(p.dia) + 1)
        p.son("tomar_pastillas", cat="interfaz")
        self._stat("curado")
        p.decir(AJ.frase("frases_tratar", remedio=str(r.get("nombre", rid)).lower(), enfermedad=e["nombre"]), True)
        return True

    def vender_farmacia(self):
        p = self.p
        if not self.si():
            return 0
        piezas, base = [], 0.0
        for r in RECETAS:
            n = self.existencias(r["id"])
            if n <= 0:
                continue
            base += self._precio(r, n)
            piezas.append(f"{n} × {str(r.get('nombre', r['id']))}")
        if not piezas:
            p.decir(AJ.frase("frases_nada_vender"), True)
            return 0
        st = self.st()
        st.productos = {}
        st.caduca = {}
        importe = max(1, int(round(base * (1 + AJ("farmacia_extra_pct") / 100.0))))
        horas = float(AJ("farmacia_horas") or 0)
        if horas > 0:
            p.pasar_horas(horas)
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("vendido_farmacia", len(piezas))
        p.decir(AJ.frase("frases_farmacia", lista=", ".join(piezas), euros=euros(importe)), True)
        return importe

    def opciones_farmacia(self):
        """En la farmacia (menus_lugar.py): usar o vender preparados naturales."""
        p = self.p
        if not self.si():
            return []
        out = []
        salud = p.sis.salud
        e = salud.actual() if salud.activo() else None
        if e is not None:
            for r in self.remedios_para(e["id"]):
                n = self.existencias(r["id"])
                out.append(Opcion(tr("Tomar {remedio} para {enfermedad} (tienes {n})").format(
                    remedio=str(r.get("nombre", r["id"])).lower(), enfermedad=e["nombre"], n=n),
                    lambda rid=r["id"]: self.tratar_enfermedad(rid),
                    ayuda=tr("Preparado natural de tu herboristería: acorta la enfermedad sin pagar la farmacia.")))
        if self.total() > 0:
            base = self.valor()
            extra = int(round(base * (1 + AJ("farmacia_extra_pct") / 100.0)))
            out.append(Opcion(tr("Vender preparados naturales a la farmacia: {euros}").format(euros=euros(extra)),
                              self.vender_farmacia,
                              ayuda=tr("La farmacia paga un {pct}% más que la cooperativa.").format(pct=AJ.entero("farmacia_extra_pct"))))
        return out

    # ------------------------------------------------------------------ el ganado
    def curar_ganado(self):
        p = self.p
        if not self.si():
            return ""
        g = p.sis.ganaderia
        if not g.activa() or not g.total_animales():
            return ""
        if not g.hay_enfermos() and not g.st().brotes:
            p.decir(AJ.frase("frases_ganado_sano"), True)
            return ""
        st = self.st()
        if int((st.productos or {}).get("remedio_vet", 0) or 0) <= 0:
            p.decir(AJ.frase("frases_sin_remedio"), True)
            return ""
        st.productos["remedio_vet"] = int(st.productos.get("remedio_vet", 0) or 0) - 1
        if st.productos["remedio_vet"] <= 0:
            st.productos.pop("remedio_vet", None)
        resultado = g.curar_con_remedio()
        self._stat("curado_ganado")
        p.decir(AJ.frase("frases_remedio_ganado", resultado=resultado), True)
        return resultado

    # ------------------------------------------------------------------ menús
    def _hacer(self, fn, *args, m=None, refrescar=None):
        res = fn(*args)
        if m is not None:
            m.refrescar(False)
        if refrescar is not None:
            refrescar()
        return res

    def _menu(self, refrescar=None):
        p, app = self.p, self.p.app
        m = None

        def ops():
            res = []
            st = self.st()
            listas = self.listas()
            if listas:
                res.append(Opcion(tr("Cosechar el jardín medicinal ({n} listas)").format(n=len(listas)),
                                  lambda: self._hacer(self.cosechar, m=m, refrescar=refrescar), callado=True,
                                  ayuda=tr("Recoge las plantas que ya han madurado y las guarda en fresco.")))
            en_crecimiento = [x for x in (st.parcelas or []) if isinstance(x, dict) and int(x.get("dias", 0) or 0) > 0]
            if en_crecimiento:
                txt = ", ".join(f"{_nombre_planta(x.get('planta'))} ({int(x.get('dias', 0))} días)" for x in en_crecimiento)
                res.append(Opcion(tr("En el jardín: {txt}").format(txt=txt), lambda: None, ayuda=tr("Los bancales ocupados y los días que les faltan.")))
            libres = self.libres()
            for x in PLANTAS:
                etiqueta = tr("Sembrar {planta} ({semilla} €, {dias} días)").format(
                    planta=x.get("nombre", x["id"]), semilla=x.get("semilla", 0), dias=x.get("dias", 1))
                if libres > 0:
                    res.append(Opcion(etiqueta, lambda x=x: self._hacer(self.sembrar, x, m=m, refrescar=refrescar), callado=True,
                                      ayuda=tr("Ocupa un bancal del jardín medicinal.")))
                else:
                    res.append(Opcion(etiqueta + " · " + tr("sin bancal libre"), lambda: None))
            ratio = max(1.0, float(AJ("secar_ratio") or 2.0))
            for x in PLANTAS:
                fresca = float((st.frescas or {}).get(x["id"], 0) or 0)
                if fresca >= ratio:
                    res.append(Opcion(tr("Secar {planta}: {fresca} kg frescos").format(
                        planta=x.get("nombre", x["id"]), fresca=fresca),
                        lambda ident=x["id"]: self._hacer(self.secar, ident, m=m, refrescar=refrescar), callado=True,
                        ayuda=tr("{ratio} kilos frescos dan 1 kilo seco; tarda {horas} horas.").format(ratio=ratio, horas=AJ("secar_horas"))))
            for r in RECETAS:
                nombre = str(r.get("nombre", r["id"]))
                planta_txt = _nombre_planta(r.get("planta"))
                etiqueta = tr("{nombre}: {kg} kg de {planta} seca").format(nombre=nombre, kg=r.get("kg", 0), planta=planta_txt)
                hay = self._hay_seco(r)
                if hay + 1e-9 >= float(r.get("kg", 0) or 0):
                    res.append(Opcion(etiqueta, lambda r=r: self._hacer(self.elaborar, r, m=m, refrescar=refrescar), callado=True,
                                      ayuda=tr("Sale {sale} × {unidades}.").format(sale=r.get("sale", 1), unidades=r.get("unidades", ""))))
                else:
                    falta = tr("Te falta {falta} kg de {planta} seca.").format(
                        falta=round(float(r.get("kg", 0) or 0) - hay, 2), planta=planta_txt)
                    res.append(Opcion(etiqueta + " · " + falta, lambda: None, ayuda=falta))
            g = p.sis.ganaderia
            if g.activa() and g.total_animales() and (g.hay_enfermos() or g.st().brotes):
                dosis = self.existencias("remedio_vet")
                etiqueta = tr("Tratar el ganado con remedio veterinario ({n} dosis)").format(n=dosis)
                if dosis > 0:
                    res.append(Opcion(etiqueta, lambda: self._hacer(self.curar_ganado, m=m, refrescar=refrescar), callado=True,
                                      ayuda=tr("Cura el brote y los animales enfermos sin pagar al veterinario; quedan unos días en periodo de retirada.")))
                else:
                    res.append(Opcion(etiqueta, lambda: self._hacer(self.curar_ganado, m=m, refrescar=refrescar), callado=True,
                                      ayuda=tr("No tienes dosis: prepara remedio veterinario en la herboristería.")))
            n = self.total()
            if n > 0:
                res.append(Opcion(tr("Vender los preparados: {n} cosas, {euros}").format(n=n, euros=euros(self.valor())),
                                  lambda: self._hacer(self.vender, m=m, refrescar=refrescar), callado=True,
                                  ayuda=tr("La cooperativa te lo compra todo al precio del día.")))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de Tu granja.")))
            return res

        m = Menu(app, tr("Jardín medicinal y herboristería: plantas, secado y preparados"), ops)
        app.abrir(m)
        return m

    def opciones_granja(self, Opcion_, refrescar=None):
        if not self.si() or not PLANTAS:
            return []
        return [Opcion_(tr("Jardín medicinal y herboristería: {n} plantas").format(n=len(PLANTAS)),
                        lambda: self._menu(refrescar), callado=True,
                        ayuda=tr("Siembra plantas medicinales, sécalas y prepáralas: infusiones, jarabes, pomadas, tinturas y remedio veterinario."))]

    def opciones_campo(self, Opcion_):
        if not self.si() or not PLANTAS:
            return []
        return [Opcion_(tr("Herboristería"), ayuda=tr("Entra en Tu granja para sembrar plantas medicinales y preparar remedios."))]


def opciones(si_no):
    return [si_no("herbolaria", tr("La herboristería: jardín medicinal, hierbas secas, preparados y remedio veterinario"),
                  tr("Con sí, que es lo de serie, en Tu granja puedes sembrar plantas medicinales, secarlas, preparar infusiones, jarabes, "
                     "pomadas, tinturas y remedio veterinario, y vender lo preparado en la cooperativa. Con no, nada de eso."))]