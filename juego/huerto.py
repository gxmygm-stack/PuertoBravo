"""Huerto, árboles frutales e invernadero de la granja (1.8.8).

- En la granja de Villaseca se puede cuidar un huerto: sembrar hortalizas en bancales, regarlas y cosecharlas.
- Los árboles frutales son de cosecha periódica: se plantan una vez y vuelven a dar fruta cada pocos días en su estación.
- El invernadero es una mejora de la granja: añade un bancal, permite sembrar en cualquier estación y resiste mejor la sequía.
- La cosecha del huerto se guarda y se vende desde el mismo menú, con variación diaria de precio y auditoría del ingreso.
- Se apaga con la opción «Huerto, árboles frutales e invernadero» y respeta la capacidad «vida» en servidores.
"""
import random

from . import contenido
from . import trabajos_mundo
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("huerto", {
    "huerto_max_camas": 2,
    "huerto_invernadero_precio": 6000,
    "huerto_max_arboles": 4,
    "huerto_riego_horas": 1.0,
    "huerto_sembrar_horas": 1.0,
    "huerto_cosechar_horas": 1.5,
    "huerto_plantar_horas": 1.0,
    "huerto_agua_dia": 30.0,
    "huerto_agua_invernadero": 12.0,
    "huerto_lluvia": 40.0,
    "huerto_agua_min": 25.0,
    "huerto_dano_seca": 12.0,
    "huerto_pasada_dias": 3,
    "huerto_dano_pasada": 15.0,
    "huerto_precio_var": 15.0,
    "huerto_bancal_precio": 1200, "huerto_bancales_max": 2,
    "huerto_maquinaria_precio": 2500, "huerto_maquinaria_max": 3,
    "huerto_maquinaria_agua": 12.0, "huerto_maquinaria_horas": 15.0,
    "huerto_jornal_dia": 25,
}, {
    "frases_sin_granja": [tr("Primero necesitas una granja en Villaseca para cuidar un huerto.")],
    "frases_compra_invernadero": [tr("Montas un invernadero en la granja: ahora tienes {camas} bancales y puedes sembrar en cualquier estación.")],
    "frases_ya_invernadero": [tr("Ya tienes un invernadero en la granja.")],
    "frases_sembrar": [tr("Siembras {cultivo} en el huerto. Estará listo en unos {dias} días si lo riegas.")],
    "frases_sembrar_inv": [tr("Siembras {cultivo} bajo el invernadero. Estará listo en unos {dias} días.")],
    "frases_fuera_estacion": [tr("No es estación de {cultivo} al aire libre; con el invernadero sí se podría sembrar.")],
    "frases_camas_llenas": [tr("No queda ningún bancal libre en el huerto.")],
    "frases_regar": [tr("Riegas el huerto. La tierra bebe con ganas.")],
    "frases_nada_que_regar": [tr("No hay nada sembrado en el huerto que regar.")],
    "frases_cosecha": [tr("Recoges la cosecha del huerto: {detalle}.")],
    "frases_nada_listo": [tr("Todavía no hay nada listo para cosechar en el huerto.")],
    "frases_plantar_arbol": [tr("Plantas un {arbol} en el huerto de la granja. Dará fruto en unos {dias} días.")],
    "frases_arboles_llenos": [tr("El huerto ya tiene todos los árboles frutales que caben.")],
    "frases_cosecha_arboles": [tr("Recoges la fruta de los árboles: {detalle}.")],
    "frases_arboles_nada": [tr("Ningún árbol tiene fruta lista para recoger ahora.")],
    "frases_venta": [tr("Vendes la cosecha del huerto: {detalle}. Te pagan {euros}.")],
    "frases_sin_cosecha": [tr("No tienes cosecha del huerto para vender.")],
    "frases_huerto_perdida": [tr("Se te ha secado un bancal del huerto y se ha perdido lo que tenía.")],
    "frases_bancal": [tr("Compras un bancal más para el huerto: ahora tienes {n}.")],
    "frases_bancal_tope": [tr("No cabe otro bancal: el huerto ya tiene los que caben.")],
    "frases_maquinaria": [tr("Instalas la mejora {n} de la maquinaria del huerto por {euros}: menos agua y menos horas de labor.")],
    "frases_maquinaria_tope": [tr("La maquinaria del huerto ya está al máximo.")],
    "frases_jornalero": [tr("Contratas un jornalero por {euros} al día: riega el huerto cada mañana y adelanta la cosecha.")],
    "frases_jornalero_no": [tr("Despides al jornalero del huerto.")],
    "frases_jornal_impagado": [tr("No has podido pagar al jornalero: deja el huerto y se va.")],
}, cero=("huerto_agua_dia", "huerto_agua_invernadero", "huerto_lluvia", "huerto_precio_var"))

HORTALIZAS = (
    {"id": "lechuga", "nombre": "lechuga", "siembra": ("primavera", "otoño"), "dias": 4, "kg": 30, "precio_kg": 1.6, "semilla": 18},
    {"id": "zanahoria", "nombre": "zanahoria", "siembra": ("primavera", "verano", "otoño", "invierno"), "dias": 5, "kg": 40, "precio_kg": 1.3, "semilla": 20},
    {"id": "pimiento", "nombre": "pimiento", "siembra": ("primavera", "verano"), "dias": 6, "kg": 35, "precio_kg": 2.0, "semilla": 24},
    {"id": "fresa", "nombre": "fresa", "siembra": ("primavera", "verano"), "dias": 5, "kg": 25, "precio_kg": 3.0, "semilla": 28},
    {"id": "acelga", "nombre": "acelga", "siembra": ("otoño", "invierno"), "dias": 4, "kg": 35, "precio_kg": 1.7, "semilla": 18},
)

ARBOLES = (
    {"id": "manzano", "arbol": "manzano", "nombre": "manzana", "precio": 550, "dias": 10, "kg": 80, "cada": 4, "cosecha": ("verano", "otoño"), "precio_kg": 1.2},
    {"id": "olivo", "arbol": "olivo", "nombre": "aceituna", "precio": 650, "dias": 14, "kg": 65, "cada": 5, "cosecha": ("otoño", "invierno"), "precio_kg": 1.9},
    {"id": "almendro", "arbol": "almendro", "nombre": "almendra", "precio": 600, "dias": 12, "kg": 50, "cada": 4, "cosecha": ("invierno", "primavera"), "precio_kg": 2.8},
)


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Huerto(Subsistema):
    nombre = "huerto"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def si(self):
        return _cfg(self.p, "huerto") is not False and contenido.permite(self.p, "huerto")

    def st(self):
        return self.j.huerto

    def _tiene_granja(self):
        mv = getattr(self.j, "mundo_vida", None)
        return bool(getattr(mv, "granja", False))

    def _est(self):
        return trabajos_mundo.estacion(self.p)

    def _aviso(self, texto):
        try:
            self.p.sis.movil.notificar(texto)
        except AttributeError:
            pass
        self.p.decir(texto)

    def _stats(self):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        for k in ("cosechas", "kilos", "arboles", "ventas"):
            st.stats[k] = int(st.stats.get(k, 0) or 0)
        return st.stats

    # ------------------------------------------------------------------ definitions
    def _hortaliza(self, ident):
        return next((h for h in HORTALIZAS if h["id"] == ident), None)

    def _especie(self, ident):
        return next((a for a in ARBOLES if a["id"] == ident), None)

    def _productos(self):
        mp = {}
        for h in HORTALIZAS:
            mp[h["id"]] = (h["nombre"], float(h["precio_kg"]))
        for a in ARBOLES:
            mp[a["id"]] = (a["nombre"], float(a["precio_kg"]))
        return mp

    def _nombre(self, ident):
        dato = self._productos().get(ident)
        return tr(dato[0]) if dato else str(ident)

    def _detalle(self, cantidades):
        partes = []
        for ident, kg in cantidades.items():
            n = int(kg or 0)
            if n > 0:
                partes.append(tr("{kg} kg de {nombre}").format(kg=n, nombre=self._nombre(ident)))
        return ", ".join(partes) if partes else tr("nada")

    # ------------------------------------------------------------------ bancales
    def _camas(self):
        st = self.st()
        if not isinstance(st.camas, list):
            st.camas = []
        tope = (AJ.entero("huerto_max_camas") if st.invernadero else 1) + max(0, int(st.bancales or 0))
        while len(st.camas) < tope:
            st.camas.append({"cultivo": None})
        if len(st.camas) > tope:
            st.camas = st.camas[:tope]
        return st.camas

    def _cama_libre(self):
        for i, cama in enumerate(self._camas()):
            if not cama.get("cultivo"):
                return i
        return None

    def comprar_invernadero(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        if st.invernadero:
            return AJ.frase("frases_ya_invernadero")
        if not p.pagar(AJ.entero("huerto_invernadero_precio")):
            return ""
        st.invernadero = True
        camas = self._camas()
        p.son("llaves_local", cat="interfaz")
        return AJ.frase("frases_compra_invernadero", camas=len(camas))

    def comprar_bancal(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        if int(st.bancales or 0) >= AJ.entero("huerto_bancales_max"):
            return AJ.frase("frases_bancal_tope")
        if not p.pagar(AJ.entero("huerto_bancal_precio")):
            return ""
        st.bancales = int(st.bancales or 0) + 1
        p.son("llaves_local", cat="interfaz")
        return AJ.frase("frases_bancal", n=len(self._camas()))

    def comprar_maquinaria(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        nivel = max(0, int(st.maquinaria or 0))
        if nivel >= AJ.entero("huerto_maquinaria_max"):
            return AJ.frase("frases_maquinaria_tope")
        coste = AJ.entero("huerto_maquinaria_precio") * (nivel + 1)
        if not p.pagar(coste):
            return ""
        st.maquinaria = nivel + 1
        p.son("llaves_local", cat="interfaz")
        return AJ.frase("frases_maquinaria", n=st.maquinaria, euros=euros(coste))

    def jornalero(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        st.jornalero = not bool(st.jornalero)
        return AJ.frase("frases_jornalero" if st.jornalero else "frases_jornalero_no",
                        euros=euros(AJ.entero("huerto_jornal_dia")))

    def sembrar(self, ident):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        h = self._hortaliza(ident)
        if h is None:
            return ""
        est = self._est()
        if not st.invernadero and est not in h["siembra"]:
            return AJ.frase("frases_fuera_estacion", cultivo=tr(h["nombre"]))
        i = self._cama_libre()
        if i is None:
            return AJ.frase("frases_camas_llenas")
        if not p.pagar(int(h["semilla"])):
            return ""
        self._camas()[i] = {"cultivo": ident, "siembra": int(p.dia), "salud": 100.0, "agua": 100.0}
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("huerto_sembrar_horas"))
        p.son("hojas_rama", cat="interfaz", vol=0.5)
        if st.invernadero:
            return AJ.frase("frases_sembrar_inv", cultivo=tr(h["nombre"]), dias=int(h["dias"]))
        return AJ.frase("frases_sembrar", cultivo=tr(h["nombre"]), dias=int(h["dias"]))

    def regar(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        camas = [c for c in self._camas() if c.get("cultivo")]
        if not camas:
            return AJ.frase("frases_nada_que_regar")
        for c in camas:
            c["agua"] = 100.0
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("huerto_riego_horas"))
        p.son("riego", cat="interfaz")
        return AJ.frase("frases_regar")

    def _horas_cosecha(self):
        nivel = max(0, int(self.st().maquinaria or 0))
        return max(0.25, AJ("huerto_cosechar_horas") * (1.0 - AJ("huerto_maquinaria_horas") * nivel / 100.0))

    def cama_lista(self, cama):
        if not cama or not cama.get("cultivo"):
            return False
        h = self._hortaliza(cama["cultivo"])
        if h is None:
            return False
        return int(self.p.dia) - int(cama.get("siembra", self.p.dia)) >= int(h["dias"])

    def cosechar_camas(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        recogido = {}
        for cama in self._camas():
            if not self.cama_lista(cama):
                continue
            h = self._hortaliza(cama["cultivo"])
            kg = max(1, int(int(h["kg"]) * max(0.0, min(100.0, float(cama.get("salud", 100)))) / 100.0))
            recogido[h["id"]] = recogido.get(h["id"], 0) + kg
            cama.clear()
            cama["cultivo"] = None
        if not recogido:
            return AJ.frase("frases_nada_listo")
        st.cosecha = st.cosecha if isinstance(st.cosecha, dict) else {}
        total = 0
        for ident, kg in recogido.items():
            st.cosecha[ident] = int(st.cosecha.get(ident, 0) or 0) + kg
            total += kg
        stats = self._stats()
        stats["cosechas"] += 1
        stats["kilos"] += total
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(self._horas_cosecha())
        p.son("saco_cargar", cat="interfaz")
        return AJ.frase("frases_cosecha", detalle=self._detalle(recogido))

    # ------------------------------------------------------------------ árboles frutales
    def plantar_arbol(self, ident):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        a = self._especie(ident)
        if a is None:
            return ""
        if not isinstance(st.arboles, list):
            st.arboles = []
        if len(st.arboles) >= AJ.entero("huerto_max_arboles"):
            return AJ.frase("frases_arboles_llenos")
        if not p.pagar(int(a["precio"])):
            return ""
        st.arboles.append({"especie": ident, "plantado": int(p.dia), "ultima": 0})
        self._stats()["arboles"] += 1
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("huerto_plantar_horas"))
        p.son("hojas_rama", cat="interfaz", vol=0.5)
        return AJ.frase("frases_plantar_arbol", arbol=tr(a["arbol"]), dias=int(a["dias"]))

    def arbol_listo(self, arbol, dia=None):
        if not isinstance(arbol, dict):
            return False
        a = self._especie(arbol.get("especie"))
        if a is None:
            return False
        d = int(self.p.dia if dia is None else dia)
        if d - int(arbol.get("plantado", d)) < int(a["dias"]):
            return False
        if arbol.get("ultima") and d - int(arbol["ultima"]) < int(a["cada"]):
            return False
        return self._est() in a["cosecha"]

    def cosechar_arboles(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        if not isinstance(st.arboles, list):
            st.arboles = []
        recogido = {}
        for arbol in st.arboles:
            if not self.arbol_listo(arbol):
                continue
            a = self._especie(arbol["especie"])
            kg = int(a["kg"])
            recogido[a["id"]] = recogido.get(a["id"], 0) + kg
            arbol["ultima"] = int(p.dia)
        if not recogido:
            return AJ.frase("frases_arboles_nada")
        st.cosecha = st.cosecha if isinstance(st.cosecha, dict) else {}
        total = 0
        for ident, kg in recogido.items():
            st.cosecha[ident] = int(st.cosecha.get(ident, 0) or 0) + kg
            total += kg
        stats = self._stats()
        stats["cosechas"] += 1
        stats["kilos"] += total
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(self._horas_cosecha())
        p.son("saco_cargar", cat="interfaz")
        return AJ.frase("frases_cosecha_arboles", detalle=self._detalle(recogido))

    # ------------------------------------------------------------------ venta
    def precio_hoy(self):
        var = AJ("huerto_precio_var") / 100.0
        try:
            return 1.0 + random.Random(int(self.p.dia) * 7919 + 31).uniform(-var, var)
        except (TypeError, ValueError):
            return 1.0

    def vender_cosecha(self):
        p, st = self.p, self.st()
        if not self.si():
            return ""
        if not self._tiene_granja():
            return AJ.frase("frases_sin_granja")
        if not isinstance(st.cosecha, dict) or not st.cosecha:
            return AJ.frase("frases_sin_cosecha")
        mp = self._productos()
        total = 0.0
        kg_total = 0
        detalle = {}
        f = self.precio_hoy()
        for ident, kg in st.cosecha.items():
            n = int(kg or 0)
            if n <= 0 or ident not in mp:
                continue
            detalle[ident] = n
            kg_total += n
            total += n * mp[ident][1] * f
        if kg_total <= 0:
            st.cosecha = {}
            return AJ.frase("frases_sin_cosecha")
        n_euros = max(1, int(round(total)))
        st.cosecha = {}
        stats = self._stats()
        stats["ventas"] += n_euros
        contenido.ingreso(p, "vida", n_euros)
        p.dar_dinero(n_euros)
        return AJ.frase("frases_venta", detalle=self._detalle(detalle), euros=euros(n_euros))

    # ------------------------------------------------------------------ paso del día
    def _al_dia(self, dia=None):
        p, st = self.p, self.st()
        if not self.si() or not self._tiene_granja():
            return
        if st.jornalero:
            if p.pagar(AJ.entero("huerto_jornal_dia")):
                for cama in self._camas():
                    if cama.get("cultivo"):
                        cama["agua"] = 100.0
            else:
                st.jornalero = False
                self._aviso(AJ.frase("frases_jornal_impagado"))
        gasto = max(0.1, 1.0 - AJ("huerto_maquinaria_agua") * max(0, int(st.maquinaria or 0)) / 100.0)
        perdidas = 0
        for cama in self._camas():
            if not cama.get("cultivo"):
                continue
            h = self._hortaliza(cama["cultivo"])
            if h is None:
                cama.clear()
                cama["cultivo"] = None
                continue
            if st.invernadero:
                cama["agua"] = max(0.0, float(cama.get("agua", 0)) - AJ("huerto_agua_invernadero") * gasto)
            elif p.lluvia:
                cama["agua"] = min(100.0, float(cama.get("agua", 0)) + AJ("huerto_lluvia"))
            else:
                cama["agua"] = max(0.0, float(cama.get("agua", 0)) - AJ("huerto_agua_dia") * gasto)
            salud = float(cama.get("salud", 100.0))
            if float(cama.get("agua", 0)) < AJ("huerto_agua_min"):
                salud -= AJ("huerto_dano_seca")
            lista = int(p.dia) - int(cama.get("siembra", p.dia)) >= int(h["dias"])
            if lista and (int(p.dia) - int(cama.get("siembra", p.dia)) - int(h["dias"])) >= AJ.entero("huerto_pasada_dias"):
                salud -= AJ("huerto_dano_pasada")
            cama["salud"] = max(0.0, min(100.0, salud))
            if cama["salud"] <= 0:
                cama.clear()
                cama["cultivo"] = None
                perdidas += 1
        if perdidas:
            self._aviso(AJ.frase("frases_huerto_perdida"))

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        camas = self._camas()
        inv = tr("sí") if st.invernadero else tr("no")
        jor = tr("sí") if st.jornalero else tr("no")
        return tr("Huerto: {camas} bancales, {arboles} árboles frutales, invernadero {inv}, maquinaria {nivel}, jornalero {jor}. Cosecha guardada: {cosecha}.").format(
            camas=len(camas), arboles=len(st.arboles or []), inv=inv, nivel=max(0, int(st.maquinaria or 0)),
            jor=jor, cosecha=self._detalle(st.cosecha or {}))

    def opciones_menu(self):
        if not self.si() or not self._tiene_granja():
            return []
        return [Opcion(tr("Huerto, árboles frutales e invernadero"), self.menu,
                       ayuda=tr("Siembra y riega hortalizas, planta árboles frutales, monta un invernadero y vende la cosecha de la granja."))]

    def menu(self):
        p, st = self.p, self.st()

        def decir(fn):
            def f():
                t = fn()
                if t:
                    p.app.decir(t, True)
                m.refrescar(False)
            return f

        def cerrar_y(fn):
            def f():
                pila = getattr(p.app, "pila", None)
                if pila:
                    p.app.cerrar(pila[-1])
                t = fn()
                if t:
                    p.app.decir(t, True)
                m.refrescar(False)
            return f

        def sembrar():
            est = self._est()
            ops = []
            for h in HORTALIZAS:
                if not st.invernadero and est not in h["siembra"]:
                    continue
                ops.append(Opcion(
                    tr("{nombre}: semilla {s}, listo en {d} días, unos {kg} kilos").format(
                        nombre=tr(h["nombre"]), s=euros(int(h["semilla"])), d=int(h["dias"]), kg=int(h["kg"])),
                    cerrar_y(lambda i=h["id"]: self.sembrar(i)),
                    ayuda=tr("Se paga a {e} el kilo, más o menos según el día. Crece bien {est}.").format(
                        e=round(float(h["precio_kg"]), 2), est=", ".join(tr(x) for x in h["siembra"]))))
            if not ops:
                return _no(p, tr("Ahora no se puede sembrar nada al aire libre."))
            _abrir_sub(tr("¿Qué siembras?"), ops)

        def plantar():
            ops = []
            for a in ARBOLES:
                ops.append(Opcion(
                    tr("{nombre}: {precio}, fruto en {d} días, unos {kg} kilos cada {cada} días").format(
                        nombre=tr(a["arbol"]), precio=euros(int(a["precio"])), d=int(a["dias"]), kg=int(a["kg"]), cada=int(a["cada"])),
                    cerrar_y(lambda i=a["id"]: self.plantar_arbol(i)),
                    ayuda=tr("Solo da fruta en su estación ({est}). Es de cosecha periódica.").format(
                        est=", ".join(tr(x) for x in a["cosecha"]))))
            _abrir_sub(tr("¿Qué árbol plantas?"), ops)

        def _abrir_sub(titulo, opciones):
            sm = Menu(p.app, titulo, opciones + [Opcion(tr("Volver"), lambda: p.app.cerrar(sm))])
            p.app.abrir(sm)

        def ops():
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo está el huerto de la granja. Intro lo vuelve a leer."))]
            if not self._tiene_granja():
                lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
                return lista
            lista.append(Opcion(tr("Regar el huerto: {h} hora").format(h=int(AJ("huerto_riego_horas"))),
                                decir(self.regar), ayuda=tr("Riega todos los bancales sembrados. Sin agua, las plantas se secan.")))
            lista.append(Opcion(tr("Sembrar en el huerto"), sembrar,
                                ayuda=tr("Con invernadero se siembra en cualquier estación; si no, según la estación.")))
            lista.append(Opcion(tr("Cosechar los bancales"), decir(self.cosechar_camas),
                                ayuda=tr("La cosecha se guarda para venderla desde este mismo menú.")))
            lista.append(Opcion(tr("Plantar un árbol frutal"), plantar,
                                ayuda=tr("Los árboles frutales se plantan una vez y vuelven a dar fruta cada pocos días en su estación.")))
            lista.append(Opcion(tr("Recoger la fruta de los árboles"), decir(self.cosechar_arboles),
                                ayuda=tr("Recoge la fruta madura de todos los árboles listos.")))
            if not st.invernadero:
                lista.append(Opcion(tr("Montar el invernadero: {e}").format(e=euros(AJ.entero("huerto_invernadero_precio"))),
                                    decir(self.comprar_invernadero),
                                    ayuda=tr("Añade un bancal, permite sembrar fuera de estación y gasta menos agua.")))
            if int(st.bancales or 0) < AJ.entero("huerto_bancales_max"):
                lista.append(Opcion(tr("Comprar un bancal más: {e}").format(e=euros(AJ.entero("huerto_bancal_precio"))),
                                    decir(self.comprar_bancal),
                                    ayuda=tr("Cada bancal extra deja sembrar una hortaliza más a la vez.")))
            if int(st.maquinaria or 0) < AJ.entero("huerto_maquinaria_max"):
                coste = AJ.entero("huerto_maquinaria_precio") * (int(st.maquinaria or 0) + 1)
                lista.append(Opcion(tr("Mejorar la maquinaria del huerto: {e}").format(e=euros(coste)),
                                    decir(self.comprar_maquinaria),
                                    ayuda=tr("Cada mejora gasta menos agua y reduce las horas de cosecha.")))
            lista.append(Opcion(
                tr("Despedir al jornalero") if st.jornalero else
                tr("Contratar un jornalero: {e} al día").format(e=euros(AJ.entero("huerto_jornal_dia"))),
                decir(self.jornalero),
                ayuda=tr("El jornalero riega el huerto cada mañana; si no le pagas el jornal, se va.")))
            if st.cosecha:
                lista.append(Opcion(lambda: tr("Vender la cosecha del huerto: {detalle}").format(detalle=self._detalle(st.cosecha)),
                                    decir(self.vender_cosecha), ayuda=tr("El precio cambia un poco cada día.")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Huerto e invernadero de la granja"), ops)
        p.app.abrir(m)
        return m


def _no(p, texto):
    if hasattr(p, "app") and p.app is not None:
        p.app.decir(texto, True)


def opciones(si_no):
    return [si_no("huerto", tr("Huerto, árboles frutales e invernadero"),
                  tr("Con sí, que es lo de serie, en tu granja de Villaseca puedes sembrar y regar hortalizas, plantar árboles frutales de cosecha periódica, montar un invernadero, comprar bancales y maquinaria, contratar un jornalero y vender la cosecha. Con no, la opción desaparece del menú de la granja."))]