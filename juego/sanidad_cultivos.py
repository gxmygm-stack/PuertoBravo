"""Sanidad de los cultivos: fertilidad, rotación, plagas, tratamientos y buenas prácticas (1.8.8).

- Fertilidad del suelo (0–100): rotar de cultivo al sembrar la sube; repetir el mismo cultivo la agota.
- Abono verde (hierba entre cosechas, 35 €): sube la fertilidad de golpe, con espera de tres días.
- Inspeccionar el cultivo una vez al día: con fertilidad baja hay más probabilidad de plaga.
- Tratar la plaga: ecológico (45 €, éxito medio, cuida el suelo) o químico (85 €, casi seguro, resta fertilidad).
- Análisis de suelo semanal (40 €) y ayuda de buenas prácticas semanal: con fertilidad ≥ 70 y sin plaga cobras
  180 € de la cooperativa, que pasan por contenido.ingreso(p, "vida", ...).
- Todo se apaga con la opción «Sanidad de los cultivos» y respeta la capacidad «vida» en servidores.
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

COSTE_ABONO_VERDE = 35
COSTE_ANALISIS = 40
COSTE_ECOLOGICO = 45
COSTE_QUIMICO = 85
AYUDA_BUENAS_PRACTICAS = 180
ESPERA = {"abono": 3, "analisis": 7, "ayuda": 7, "inspeccion": 1}


@registrar
class SanidadCultivos(Subsistema):
    nombre = "sanidad_cultivos"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["sanidad_cultivos"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "sanidad_cultivos")

    def st(self):
        return self.j.sanidad_cultivos

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10061 + int(self.p.reloj) * 59 + int(sal))

    def _horas(self, h):
        if hasattr(self.p, "pasar_horas"):
            self.p.pasar_horas(float(h))

    def _listo(self, clave):
        ultimo = int((self.st().ultima or {}).get(clave, -999))
        return int(self.p.dia) - ultimo >= ESPERA[clave]

    def _marcar(self, clave):
        st = self.st()
        st.ultima = dict(st.ultima or {})
        st.ultima[clave] = int(self.p.dia)

    def _parcela(self):
        f = getattr(self.p, "parcela", None)
        return f() if callable(f) else {}

    def _tiene_parcela(self):
        f = getattr(self.p, "parcela_tiene", None)
        if callable(f):
            try:
                return bool(f())
            except (KeyError, TypeError):
                return False
        return bool(self._parcela())

    def _cultivo_actual(self):
        f = getattr(self.p, "parcela_cultivo", None)
        if callable(f):
            try:
                return f()
            except (KeyError, TypeError):
                return None
        return self._parcela().get("cultivo")

    def _pagar_legal(self, cantidad):
        n = int(round(cantidad))
        if n <= 0:
            return 0
        self.p.dar_dinero(n)
        contenido.ingreso(self.p, "vida", n)
        return n

    def _subir_fertilidad(self, n):
        st = self.st()
        st.fertilidad = max(0, min(100, int(st.fertilidad or 0) + int(n)))

    # ------------------------------------------------------------------ siembra (lo llama trabajos_mundo)
    def al_sembrar(self, cultivo):
        """Cada siembra anota el cultivo: cambiar de cultivo rota y sube el suelo; repetir lo agota."""
        if not self.si():
            return
        cid = str(cultivo.get("id", "") or "")
        if not cid:
            return
        st = self.st()
        anterior = str(st.ultimo_cultivo or "")
        if anterior and anterior != cid:
            st.rotaciones = int(st.rotaciones or 0) + 1
            self._subir_fertilidad(6)
        elif anterior and anterior == cid:
            self._subir_fertilidad(-10)
        st.ultimo_cultivo = cid

    # ------------------------------------------------------------------ suelo y plagas
    def abonar_verde(self):
        if not self.si():
            return ""
        if not self._tiene_parcela():
            return tr("Necesitas una parcela en Villaseca para sembrar abono verde.")
        if self._cultivo_actual() is not None:
            return tr("Primero cosecha lo que tienes sembrado: el abono verde va entre cosechas.")
        if not self._listo("abono"):
            return tr("El abono verde tarda unos días en brotar: espera antes de volver a sembrarlo.")
        if not self.p.pagar(COSTE_ABONO_VERDE):
            return ""
        self._horas(2)
        self._marcar("abono")
        self._subir_fertilidad(12)
        st = self.st()
        st.abono_verde = int(st.abono_verde or 0) + 1
        return tr("Siembras abono verde por {euros}: el suelo sube a {f} de fertilidad.").format(
            euros=COSTE_ABONO_VERDE, f=int(st.fertilidad or 0))

    def analizar_suelo(self):
        if not self.si():
            return ""
        if not self._tiene_parcela():
            return tr("Necesitas una parcela en Villaseca para analizar el suelo.")
        if not self._listo("analisis"):
            return tr("El análisis del suelo ya se ha hecho esta semana; vuelve dentro de siete días.")
        if not self.p.pagar(COSTE_ANALISIS):
            return ""
        self._horas(1)
        self._marcar("analisis")
        st = self.st()
        st.analisis = int(st.analisis or 0) + 1
        f = int(st.fertilidad or 0)
        if f >= 70:
            consejo = tr("Está muy fértil: pide ya la ayuda de buenas prácticas.")
        elif f >= 40:
            consejo = tr("Está aceptable: rota de cultivo para no agotarlo.")
        else:
            consejo = tr("Está pobre: siembra abono verde y no repitas cultivo.")
        return tr("Análisis de suelo: fertilidad {f} de 100, último cultivo {c}. {consejo}").format(
            f=f, c=tr("ninguno") if not st.ultimo_cultivo else st.ultimo_cultivo, consejo=consejo)

    def inspeccionar_cultivo(self):
        if not self.si():
            return ""
        if not self._tiene_parcela() or self._cultivo_actual() is None:
            return tr("No tienes ningún cultivo sembrado que inspeccionar.")
        if not self._listo("inspeccion"):
            return tr("Hoy ya has recorrido el cultivo; vuelve a mirar mañana.")
        self._horas(1)
        self._marcar("inspeccion")
        st = self.st()
        if int(st.plaga or 0) > 0:
            return tr("La plaga sigue en el cultivo: trátala cuanto antes.")
        prob = 0.28 + (0.25 if int(st.fertilidad or 0) < 35 else 0.0) - min(0.15, 0.05 * int(st.rotaciones or 0))
        if self._ruido(11).random() < max(0.05, prob):
            st.plaga = 1
            return tr("Encuentras una plaga en el cultivo: hay que tratarla antes de que se extienda.")
        return tr("El cultivo se ve sano: ni plagas ni manchas por ahora.")

    def tratar_plaga_ecologico(self):
        if not self.si():
            return ""
        if int(self.st().plaga or 0) <= 0:
            return tr("No hay ninguna plaga que tratar en el cultivo.")
        if not self.p.pagar(COSTE_ECOLOGICO):
            return ""
        self._horas(2)
        if self._ruido(21).random() < 0.70:
            st = self.st()
            st.plaga = 0
            st.tratamientos = int(st.tratamientos or 0) + 1
            st.plagas_curadas = int(st.plagas_curadas or 0) + 1
            self._subir_fertilidad(2)
            return tr("Tratas la plaga con producto ecológico y desaparece sin castigar el suelo.")
        return tr("El tratamiento ecológico no llega a tiempo: la plaga sigue ahí.")

    def tratar_plaga_quimico(self):
        if not self.si():
            return ""
        if int(self.st().plaga or 0) <= 0:
            return tr("No hay ninguna plaga que tratar en el cultivo.")
        if not self.p.pagar(COSTE_QUIMICO):
            return ""
        self._horas(1)
        self._subir_fertilidad(-6)
        if self._ruido(31).random() < 0.95:
            st = self.st()
            st.plaga = 0
            st.tratamientos = int(st.tratamientos or 0) + 1
            st.plagas_curadas = int(st.plagas_curadas or 0) + 1
            return tr("El químico acaba con la plaga al momento, pero el suelo pierde fertilidad.")
        return tr("El químico se queda corto y además castiga el suelo: la plaga sigue viva.")

    def subvencion_buenas_practicas(self):
        if not self.si():
            return ""
        if not self._tiene_parcela():
            return tr("Necesitas una parcela en Villaseca para cobrar la ayuda de buenas prácticas.")
        if not self._listo("ayuda"):
            return tr("La ayuda de buenas prácticas se cobra una vez por semana; vuelve dentro de siete días.")
        st = self.st()
        if int(st.fertilidad or 0) < 70 or int(st.plaga or 0) > 0:
            return tr("La cooperativa exige fertilidad de 70 o más y ningún brote de plaga activo.")
        self._horas(1)
        self._marcar("ayuda")
        st.subvenciones = int(st.subvenciones or 0) + 1
        self._pagar_legal(AYUDA_BUENAS_PRACTICAS)
        return tr("Cobras la ayuda de buenas prácticas de la cooperativa: {euros}.").format(euros=AYUDA_BUENAS_PRACTICAS)

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        return tr("Suelo: fertilidad {f} de 100, último cultivo {c}, plaga: {plaga}, rotaciones {r}, abonos verdes {a}, tratamientos {t}.").format(
            f=int(st.fertilidad or 0), c=tr("ninguno") if not st.ultimo_cultivo else st.ultimo_cultivo,
            plaga=tr("activa") if int(st.plaga or 0) else tr("ninguna"),
            r=int(st.rotaciones or 0), a=int(st.abono_verde or 0), t=int(st.tratamientos or 0))

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Sanidad de los cultivos"), self.menu,
                        ayuda=tr("Fertilidad del suelo, rotación, abono verde, plagas, tratamientos y buenas prácticas."))]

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

        def ops():
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo está el suelo, el cultivo y la plaga."))]
            lista.append(Opcion(tr("Analizar el suelo: {euros}").format(euros=COSTE_ANALISIS), decir(self.analizar_suelo),
                                ayuda=tr("Una vez por semana. Dice la fertilidad y da un consejo.")))
            lista.append(Opcion(tr("Sembrar abono verde: {euros}").format(euros=COSTE_ABONO_VERDE), decir(self.abonar_verde),
                                ayuda=tr("Entre cosechas. Sube la fertilidad del suelo.")))
            lista.append(Opcion(tr("Inspeccionar el cultivo"), decir(self.inspeccionar_cultivo),
                                ayuda=tr("Una vez al día. Un suelo pobre trae más plagas.")))
            lista.append(Opcion(tr("Tratar la plaga en ecológico: {euros}").format(euros=COSTE_ECOLOGICO),
                                decir(self.tratar_plaga_ecologico),
                                ayuda=tr("Éxito medio, pero cuida el suelo.")))
            lista.append(Opcion(tr("Tratar la plaga con químico: {euros}").format(euros=COSTE_QUIMICO),
                                decir(self.tratar_plaga_quimico),
                                ayuda=tr("Casi siempre funciona, pero resta fertilidad.")))
            lista.append(Opcion(tr("Cobrar la ayuda de buenas prácticas: {euros}").format(euros=AYUDA_BUENAS_PRACTICAS),
                                decir(self.subvencion_buenas_practicas),
                                ayuda=tr("Semanal. Exige fertilidad de 70 o más y ninguna plaga activa.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Sanidad de los cultivos"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("sanidad_cultivos", tr("Sanidad de los cultivos"),
                  tr("Con sí, que es lo de serie, en el móvil puedes analizar el suelo, sembrar abono verde entre cosechas, inspeccionar y tratar plagas en ecológico o con químico y cobrar la ayuda de buenas prácticas. Al sembrar en tu parcela se anota la rotación y sube o baja la fertilidad. Con no, la opción desaparece."))]