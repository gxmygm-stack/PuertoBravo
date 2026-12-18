"""Caza furtiva y mercado negro del campo: piezas, carne enferma y medicamentos ilegales (1.8.8).

- Cazar furtivo una vez al día (necesita arma cargada): deja piezas de trofeo y órganos que se venden en el
  mercado negro; si te pilla el guarda, multa y estrella.
- Vender las piezas al intermediario: 180 € cada una; se pueden vender todas de golpe.
- Degüello clandestino cada dos días: carne de dudosa procedencia para vender.
- Vender carne enferma: hasta 5 unidades al día; el comprador puede intoxicarse y denunciarte.
- Traficar con medicamentos veterinarios ilegales: compras un lote por 90 € y lo colocas a ganaderos
  por 240–380 €; si te pilla el veterinario oficial, multa y estrella.
- Todo el dinero pasa por contenido.ingreso(p, "bajos_fondos", ...) y respeta la capacidad «delitos» en
  servidores; sin conexión funciona igual. Se apaga con la opción «Caza furtiva y mercado negro».
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

PRECIO_PIEZA = 180
PRECIO_CARNE = 65
COSTE_MEDI = 90
ESPERA = {"furtivo": 1, "matadero": 2, "venta_carne": 1, "medi": 3}


@registrar
class Furtivismo(Subsistema):
    nombre = "furtivismo"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["furtivismo"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "furtivismo")

    def st(self):
        return self.j.furtivismo

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10067 + int(self.p.reloj) * 61 + int(sal))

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

    def _arma_lista(self):
        p = self.p
        arma = getattr(p.j, "arma", "punos") or "punos"
        if arma == "punos":
            return False
        datos = (getattr(p.j, "armas", None) or {}).get(arma) or {}
        return int(datos.get("cargador", 0) or 0) + int(datos.get("reserva", 0) or 0) > 0

    def _cobrar(self, n):
        n = int(round(n))
        if n <= 0:
            return 0
        self.p.dar_dinero(n)
        st = self.st()
        st.beneficio = int(st.beneficio or 0) + n
        contenido.ingreso(self.p, "bajos_fondos", n)
        return n

    def _manchar(self, puntos):
        self.p.j.estrellas = min(5, max(0, int(getattr(self.p.j, "estrellas", 0) or 0)) + int(puntos))

    def _multa(self, cantidad):
        self.p.pagar(int(cantidad))
        return cantidad

    # ------------------------------------------------------------------ actividades
    def cazar_furtivo(self):
        if not self.si():
            return ""
        if not self._arma_lista():
            return tr("Para cazar furtivo hace falta un arma cargada.")
        if not self._listo("furtivo"):
            return tr("Hoy ya has salido a cazar furtivo; el monte está revuelto y el guarda ronda.")
        self._horas(2)
        self._marcar("furtivo")
        if self._ruido(11).random() < 0.6:
            piezas = 1 + int(self._ruido(12).uniform(0, 2.99))
            st = self.st()
            st.furtivos = int(st.furtivos or 0) + 1
            st.piezas = int(st.piezas or 0) + piezas
            return tr("Cazas furtivo y preparas {n} piezas para el mercado negro: trofeos y órganos guardados.").format(n=piezas)
        self._manchar(1)
        self._multa(200)
        return tr("El guarda del coto te sorprende y te denuncia: multa de 200 euros y una estrella.")

    def vender_piezas(self):
        if not self.si():
            return ""
        st = self.st()
        piezas = int(st.piezas or 0)
        if piezas <= 0:
            return tr("No tienes piezas del mercado negro para vender.")
        total = self._cobrar(piezas * PRECIO_PIEZA)
        st.piezas = 0
        return tr("El intermediario se lleva {n} piezas por {euros}: trofeos y órganos fuera del país.").format(
            n=piezas, euros=total)

    def deguello_clandestino(self):
        if not self.si():
            return ""
        if not self._listo("matadero"):
            return tr("El matadero clandestino está todavía lleno: espera un par de días.")
        self._horas(3)
        self._marcar("matadero")
        if self._ruido(21).random() < 0.72:
            piezas = 3 + int(self._ruido(22).uniform(0, 3.99))
            st = self.st()
            st.mataderos = int(st.mataderos or 0) + 1
            st.carne = int(st.carne or 0) + piezas
            return tr("Degüellas sin inspección y sacas {n} piezas de carne de dudosa procedencia.").format(n=piezas)
        self._manchar(1)
        self._multa(250)
        return tr("La inspección veterinaria cae sobre el matadero: pierdes la partida y te llega la multa.")

    def vender_carne_enferma(self, n=5):
        if not self.si():
            return ""
        st = self.st()
        tengo = int(st.carne or 0)
        if tengo <= 0:
            return tr("No tienes carne de dudosa procedencia para vender.")
        if not self._listo("venta_carne"):
            return tr("Hoy ya has colocado carne del matadero; los compradores desconfían de repetir.")
        n = max(1, min(int(n), tengo))
        self._horas(1)
        self._marcar("venta_carne")
        total = self._cobrar(n * PRECIO_CARNE)
        st.carne = tengo - n
        st.carne_vendida = int(st.carne_vendida or 0) + n
        if self._ruido(31).random() < 0.35:
            self._manchar(1)
            self._multa(280)
            return tr("Vendes {n} piezas por {euros}, pero alguien se intoxica y te denuncia: multa de 280 euros y una estrella.").format(
                n=n, euros=total)
        return tr("Colocas {n} piezas de carne a un mayorista sin escrúpulos por {euros}.").format(n=n, euros=total)

    def traficar_medicamentos(self):
        if not self.si():
            return ""
        if not self._listo("medi"):
            return tr("El veterinario oficial anda sobre aviso: espera tres días antes de mover otro lote.")
        if not self.p.pagar(COSTE_MEDI):
            return ""
        self._horas(2)
        self._marcar("medi")
        if self._ruido(41).random() < 0.68:
            total = self._cobrar(COSTE_MEDI + 150 + self._ruido(42).uniform(0, 140))
            st = self.st()
            st.medicamentos = int(st.medicamentos or 0) + 1
            return tr("Colocas un lote de medicamentos veterinarios ilegales a ganaderos: {euros} de beneficio.").format(euros=total)
        self._manchar(1)
        self._multa(300)
        return tr("El veterinario oficial identifica el lote: pierdes los 90 euros y te multa con 300.")

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        return tr("Mercado negro: {f} cacerías furtivas, {p} piezas, {m} degüellos, {c} piezas de carne, {v} vendidas, {med} lotes de medicamentos. Beneficio: {b}.").format(
            f=int(st.furtivos or 0), p=int(st.piezas or 0), m=int(st.mataderos or 0), c=int(st.carne or 0),
            v=int(st.carne_vendida or 0), med=int(st.medicamentos or 0), b=int(st.beneficio or 0))

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Caza furtiva y mercado negro"), self.menu,
                        ayuda=tr("Cazar furtivo, vender trofeos y órganos, matadero clandestino, carne enferma y medicamentos ilegales."))]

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
            st = self.st()
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo va tu negocio en el mercado negro del campo."))]
            lista.append(Opcion(tr("Cazar furtivo"), decir(self.cazar_furtivo),
                                ayuda=tr("Una vez al día. Necesitas arma cargada; si te pillan, multa y estrella.")))
            if int(st.piezas or 0) > 0:
                lista.append(Opcion(lambda: tr("Vender las {n} piezas al intermediario: {euros}").format(
                                        n=int(st.piezas or 0), euros=int(st.piezas or 0) * PRECIO_PIEZA),
                                    decir(self.vender_piezas),
                                    ayuda=tr("Trofeos y órganos para el mercado negro, {euros} cada pieza.").format(euros=PRECIO_PIEZA)))
            lista.append(Opcion(tr("Degüello clandestino"), decir(self.deguello_clandestino),
                                ayuda=tr("Cada dos días. Saca carne de dudosa procedencia sin inspección.")))
            if int(st.carne or 0) > 0:
                lista.append(Opcion(lambda: tr("Vender carne enferma: tengo {n} piezas").format(n=int(st.carne or 0)),
                                    decir(lambda: self.vender_carne_enferma(5)),
                                    ayuda=tr("Hasta 5 piezas al día a {euros}; el comprador puede intoxicarse y denunciarte.").format(euros=PRECIO_CARNE)))
            lista.append(Opcion(tr("Traficar con medicamentos ilegales: {euros} de lote").format(euros=COSTE_MEDI),
                                decir(self.traficar_medicamentos),
                                ayuda=tr("Compras un lote y lo colocas a ganaderos; si te pillan, multa y estrella.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Caza furtiva y mercado negro"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("furtivismo", tr("Caza furtiva y mercado negro"),
                  tr("Con sí, que es lo de serie, en el móvil puedes cazar furtivo, vender trofeos y órganos al intermediario, llevar un matadero clandestino, vender carne enferma y traficar con medicamentos veterinarios ilegales. Con no, la opción desaparece."))]