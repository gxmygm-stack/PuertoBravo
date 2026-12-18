"""Vida rural y comunidad del campo: casa rural, perro pastor, concurso, fiesta, rescate y ayudas (1.8.8).

- Casa rural (agroturismo): tres niveles de mejora que dejan una renta diaria al pasar el día.
- Perro pastor: ayuda en los rescates de fauna y en los concursos, y es la compañía del campo.
- Concurso agropecuario (1 vez/semana): premio en metálico, fama y prestigio de cooperativa.
- Fiesta del pueblo (1 vez/14 días): organizarla cuesta dinero; si sale bien deja taquilla y sube la fama.
- Rescate de fauna silvestre (1 vez/día): entregar el animal a la protectora da recompensa y prestigio.
- Ayuda de comida tras una catástrofe (1 vez/semana): donas 150 € y sube fama y prestigio de cooperativa.
- El prestigio de la cooperativa (0–100) paga un bono diario a partir de 10 puntos.
- Todo el dinero legal pasa por contenido.ingreso(p, "vida", ...) y respeta la capacidad «vida» en servidores;
  sin conexión funciona igual. Se apaga con la opción «Vida rural y comunidad».
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

CASA_COSTE = (800, 2000, 4500)          # subir la casa rural al nivel 1, 2 y 3
CASA_RENTA = (0, 70, 160, 320)          # renta diaria de la casa rural según el nivel
PRECIO_PERRO_PASTOR = 220
COSTE_FIESTA = 120
DONACION_AYUDA = 150
ESPERA = {"concurso": 7, "fiesta": 14, "rescate": 1, "ayuda": 7}


@registrar
class CampoVida(Subsistema):
    nombre = "campo_vida"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["campo_vida"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "campo_vida")

    def st(self):
        return self.j.campo_vida

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10039 + int(self.p.reloj) * 53 + int(sal))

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

    def _pagar_legal(self, cantidad):
        n = int(round(cantidad))
        if n <= 0:
            return 0
        self.p.dar_dinero(n)
        contenido.ingreso(self.p, "vida", n)
        return n

    def _subir_coop(self, n):
        st = self.st()
        st.coop_fama = max(0, min(100, int(st.coop_fama or 0) + int(n)))

    # ------------------------------------------------------------------ compras y mejoras
    def comprar_perro_pastor(self):
        if not self.si():
            return ""
        if self.st().perro_pastor:
            return tr("Ya tienes un perro pastor.")
        if not self.p.pagar(PRECIO_PERRO_PASTOR):
            return ""
        self.st().perro_pastor = True
        return tr("Compras un perro pastor por {euros}: te ayuda en los rescates y en los concursos.").format(
            euros=PRECIO_PERRO_PASTOR)

    def mejorar_casa_rural(self):
        if not self.si():
            return ""
        st = self.st()
        nivel = int(st.casa_rural or 0)
        if nivel >= len(CASA_COSTE):
            return tr("La casa rural ya está en el nivel máximo.")
        coste = CASA_COSTE[nivel]
        if not self.p.pagar(coste):
            return ""
        st.casa_rural = nivel + 1
        return tr("La casa rural sube al nivel {n}: deja una renta diaria de {euros} euros al pasar el día.").format(
            n=nivel + 1, euros=CASA_RENTA[nivel + 1])

    # ------------------------------------------------------------------ actividades
    def presentarse_concurso(self):
        if not self.si():
            return ""
        if not self._listo("concurso"):
            return tr("El jurado del concurso agropecuario ya ha fallado esta semana; vuelve dentro de siete días.")
        self._horas(3)
        self._marcar("concurso")
        st = self.st()
        prob = 0.40 + float(st.fama or 0) / 50.0 + (0.15 if st.perro_pastor else 0.0) + 0.05 * int(st.casa_rural or 0)
        if self._ruido(11).random() < min(0.9, prob):
            premio = self._pagar_legal(300 + self._ruido(12).uniform(0, 300))
            st.concursos = int(st.concursos or 0) + 1
            st.fama = int(st.fama or 0) + 2
            self._subir_coop(3)
            return tr("Ganas el concurso agropecuario de la comarca: {euros} de premio y fama en el pueblo.").format(euros=premio)
        return tr("El jurado no ve nada especial este año: vuelve con mejor ganado o con el perro pastor.")

    def celebrar_fiesta(self):
        if not self.si():
            return ""
        if not self._listo("fiesta"):
            return tr("La última fiesta del pueblo aún está reciente; espera dos semanas para organizar otra.")
        if not self.p.pagar(COSTE_FIESTA):
            return ""
        self._horas(5)
        self._marcar("fiesta")
        st = self.st()
        if self._ruido(21).random() < 0.75:
            taquilla = self._pagar_legal(220 + self._ruido(22).uniform(0, 250) + 40 * int(st.casa_rural or 0))
            st.fiestas = int(st.fiestas or 0) + 1
            st.fama = int(st.fama or 0) + 1
            self._subir_coop(2)
            return tr("La fiesta del pueblo sale redonda: taquilla de {euros}, vecinos contentos y más fama.").format(euros=taquilla)
        st.fama = int(st.fama or 0) + 1
        return tr("La fiesta del pueblo se moja con la lluvia: pierdes lo gastado, pero el vecindario lo agradece.")

    def rescatar_fauna(self):
        if not self.si():
            return ""
        if not self._listo("rescate"):
            return tr("Hoy ya has peinado el campo en busca de animales heridos; mañana vuelve a mirar.")
        self._horas(2)
        self._marcar("rescate")
        st = self.st()
        prob = 0.55 + (0.15 if st.perro_pastor else 0.0) + float(st.fama or 0) / 100.0
        if self._ruido(31).random() < min(0.92, prob):
            euros = self._pagar_legal(140 + self._ruido(32).uniform(0, 90))
            st.rescates = int(st.rescates or 0) + 1
            st.fama = int(st.fama or 0) + 1
            self._subir_coop(2)
            return tr("Rescatas un animal herido y lo entregas a la protectora: {euros} y gracias de la comarca.").format(
                euros=euros)
        return tr("La protectora no ha visto nada por la zona: otra vez será.")

    def ayuda_catastrofe(self):
        if not self.si():
            return ""
        if not self._listo("ayuda"):
            return tr("Ya has donado comida esta semana; la cooperativa lleva su propio turno.")
        if not self.p.pagar(DONACION_AYUDA):
            return ""
        self._horas(2)
        self._marcar("ayuda")
        st = self.st()
        st.ayudas = int(st.ayudas or 0) + 1
        st.fama = int(st.fama or 0) + 2
        self._subir_coop(4)
        return tr("Donas {euros} en comida para los damnificados: la comarca te lo apunta en la fama y en la cooperativa.").format(
            euros=DONACION_AYUDA)

    # ------------------------------------------------------------------ paso del día
    def renta_diaria(self):
        st = self.st()
        nivel = max(0, min(len(CASA_RENTA) - 1, int(st.casa_rural or 0)))
        return CASA_RENTA[nivel] + (int(st.coop_fama or 0) // 10) * 5

    def _al_dia(self, dia=None):
        if not self.si():
            return
        renta = self.renta_diaria()
        if renta > 0:
            self._pagar_legal(renta)

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        return tr("Vida rural: casa nivel {casa}, perro pastor: {perro}, fama {fama}, cooperativa {coop}, rescates {rescates}, fiestas {fiestas}, ayudas {ayudas}, concursos {concursos}. Renta diaria: {renta}.").format(
            casa=int(st.casa_rural or 0), perro=tr("sí") if st.perro_pastor else tr("no"),
            fama=int(st.fama or 0), coop=int(st.coop_fama or 0), rescates=int(st.rescates or 0),
            fiestas=int(st.fiestas or 0), ayudas=int(st.ayudas or 0), concursos=int(st.concursos or 0),
            renta=self.renta_diaria())

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Vida rural y comunidad"), self.menu,
                        ayuda=tr("Casa rural, perro pastor, concurso, fiesta, rescate de fauna y donaciones."))]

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
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo van la casa rural, la fama y la cooperativa."))]
            if not st.perro_pastor:
                lista.append(Opcion(tr("Comprar un perro pastor: {euros}").format(euros=PRECIO_PERRO_PASTOR),
                                    decir(self.comprar_perro_pastor),
                                    ayuda=tr("Ayuda en los rescates de fauna y en los concursos agropecuarios.")))
            coste = CASA_COSTE[int(st.casa_rural or 0)] if int(st.casa_rural or 0) < len(CASA_COSTE) else 0
            if coste:
                lista.append(Opcion(tr("Mejorar la casa rural: {euros}").format(euros=coste), decir(self.mejorar_casa_rural),
                                    ayuda=tr("Cada nivel deja más renta diaria al pasar el día.")))
            lista.append(Opcion(tr("Presentarse al concurso agropecuario"), decir(self.presentarse_concurso),
                                ayuda=tr("Una vez por semana. Premio en metálico, fama y prestigio de cooperativa.")))
            lista.append(Opcion(tr("Organizar la fiesta del pueblo: {euros}").format(euros=COSTE_FIESTA),
                                decir(self.celebrar_fiesta),
                                ayuda=tr("Cuesta dinero; si sale bien deja taquilla y sube la fama.")))
            lista.append(Opcion(tr("Rescatar fauna silvestre"), decir(self.rescatar_fauna),
                                ayuda=tr("Una vez al día. Recompensa de la protectora y prestigio.")))
            lista.append(Opcion(tr("Donar comida tras una catástrofe: {euros}").format(euros=DONACION_AYUDA),
                                decir(self.ayuda_catastrofe),
                                ayuda=tr("Una vez por semana. Sube fama y prestigio de cooperativa.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Vida rural y comunidad"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("campo_vida", tr("Vida rural y comunidad"),
                  tr("Con sí, que es lo de serie, en el móvil puedes comprar un perro pastor, mejorar tu casa rural para que deje renta diaria, presentarte al concurso agropecuario, organizar la fiesta del pueblo, rescatar fauna silvestre y donar comida tras catástrofes. Con no, la opción desaparece."))]