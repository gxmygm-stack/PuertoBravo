"""Conflictos del campo: robos de ganado, defensa de la granja, jabalíes, furtivos, persecuciones y fincas (1.8.8).

- Robar ganado de noche en las fincas vecinas: dinero rápido, pero los guardas pegan y la policía apunta.
- Defender la granja de los cuatreros: varias rondas de pelea; si aguantas, cobras la recompensa del seguro.
- Los jabalíes entran a por la cosecha: espantarlos a tiros o perder un bancal del huerto.
- Patrullar el monte contra los furtivos: denuncia o pelea, con paga de la confederación.
- Persecuciones por las carreteras del campo: alcanzar a los ladrones antes de que crucen el término.
- Guerra por una finca: con gente de tu banda se toma la finca y queda un ingreso diario.
- Todo se apaga con la opción «Conflictos del campo» y respeta la capacidad «vida» en servidores.
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

# Lo que se puede hacer y cada cuánto: días de espera desde la última vez.
ESPERA = {
    "robo": 1,
    "defensa": 1,
    "jabali": 1,
    "poachers": 2,
    "persecucion": 1,
    "finca": 7,
}

# Rivales: nombre de la actividad y fuerza del rival (para las probabilidades de pelea).
RIVAL = {
    "robo": 1.6,
    "defensa": 2.4,
    "jabali": 1.2,
    "poachers": 2.0,
    "persecucion": 1.8,
    "finca": 3.2,
}


@registrar
class CampoConflictos(Subsistema):
    nombre = "campo_conflictos"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["campo_conflictos"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "campo_conflictos")

    def st(self):
        return self.j.campo_conflictos

    def _granja(self):
        mv = getattr(self.j, "mundo_vida", None)
        return bool(getattr(mv, "granja", False))

    def _gente(self):
        return [g for g in (getattr(self.j, "banda_gente", None) or []) if not g.get("baja")]

    def _arma(self):
        arma = getattr(self.j, "arma", "punos") or "punos"
        if arma == "punos":
            return 0.0
        datos = (getattr(self.j, "armas", None) or {}).get(arma) or {}
        if int(datos.get("cargador", 0) or 0) + int(datos.get("reserva", 0) or 0) > 0:
            return 1.4
        return 0.6

    def _fuerza(self):
        p = self.p
        f = 1.0 + float(p.j.hab.get("punteria", 0.0)) / 25.0
        f += self._arma()
        f += min(3, len(self._gente())) * 0.45
        return f

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10007 + int(self.p.reloj) * 37 + int(sal))

    def _herir(self, dano):
        p = self.p
        p.j.salud = max(0.0, float(p.j.salud) - float(dano))
        hasta = int(p.dia) * 1440 + int(p.reloj) + 240
        if p.j.salud <= 0.0:
            p.j.salud = 5.0
            hasta += 480
        p.j.lesion = {"id": "herida", "hasta": hasta}

    def _pelear(self, clave, sal, gana, pierde):
        """Una ronda de pelea: devuelve (victoria, texto). El rival sale de RIVAL."""
        p = self.p
        prob = 0.45 + (self._fuerza() - RIVAL[clave]) * 0.12
        prob = max(0.1, min(0.9, prob))
        if self._ruido(sal).random() < prob:
            return True, gana
        self._herir(10 + int(RIVAL[clave] * 4))
        return False, pierde

    def _delito(self, puntos, texto):
        p = self.p
        p.j.estrellas = min(5, max(0, int(getattr(p.j, "estrellas", 0) or 0)) + int(puntos))
        if hasattr(p, "avisos") and texto:
            p.avisos(texto)

    def _cobrar(self, n):
        self.p.dar_dinero(int(n))

    def _pagar_legal(self, n, texto=""):
        contenido.ingreso(self.p, "vida", int(n))
        if texto and hasattr(self.p, "avisos"):
            self.p.avisos(texto)

    def _listo(self, clave):
        ultimo = int((self.st().ultima or {}).get(clave, -999))
        return int(self.p.dia) - ultimo >= ESPERA[clave]

    def _marcar(self, clave):
        st = self.st()
        st.ultima = dict(st.ultima or {})
        st.ultima[clave] = int(self.p.dia)

    def _horas(self, h):
        if hasattr(self.p, "pasar_horas"):
            self.p.pasar_horas(float(h))

    def _son(self, ident):
        if hasattr(self.p, "son"):
            self.p.son(ident, cat="interfaz")

    # ------------------------------------------------------------------ actividades
    def robar_ganado(self):
        p = self.p
        if not self.si():
            return ""
        if not self._granja():
            return tr("Para moverte por las fincas del campo necesitas tu granja de Villaseca.")
        if not self._listo("robo"):
            return tr("Hoy ya has movido ganado; mejor no tentar a la suerte dos veces el mismo día.")
        hora = int(p.reloj)
        if not (hora >= 21 * 60 or hora < 5 * 60):
            return tr("El ganado se mueve de noche: vuelve a partir de las 21:00 o antes de las 5:00.")
        self._horas(2)
        self._marcar("robo")
        self._son("golpe")
        ok, texto = self._pelear(
            "robo", 11,
            tr("Sacas {kg} kilos de ganado de la finca vecina y lo vendes en el matadero: {euros}."),
            tr("Los guardas de la finca te sorprenden: te dan una paliza y escapas a duras penas."))
        if ok:
            kg = 120 + int(self._ruido(12).uniform(0, 80))
            self._cobrar(kg * 4.2)
            self.st().robos = int(self.st().robos or 0) + 1
            self.st().fama = int(self.st().fama or 0) + 1
            return texto.format(kg=kg, euros=round(kg * 4.2, 2))
        self._delito(1, tr("Los guardas de la finca han avisado a la policía."))
        return texto

    def defender_granja(self):
        p = self.p
        if not self.si():
            return ""
        if not self._granja():
            return tr("Primero necesitas una granja en Villaseca que defender.")
        if not self._listo("defensa"):
            return tr("La cuadrilla de cuatreros no vuelve hasta mañana; la granja está tranquila por hoy.")
        self._horas(3)
        self._marcar("defensa")
        victorias = 0
        for ronda in range(3):
            ok, _ = self._pelear(
                "defensa", 21 + ronda,
                tr("Aguantas la ronda {n}."),
                tr("Los cuatreros te superan en la ronda {n}."))
            if ok:
                victorias += 1
        self._son("golpe")
        if victorias >= 2:
            pago = 400 + 150 * victorias
            self._pagar_legal(pago)
            self.st().defensas = int(self.st().defensas or 0) + 1
            self.st().fama = int(self.st().fama or 0) + 2
            return tr("La cuadrilla huye con {bajas} heridos: el seguro de la granja te paga {euros}.").format(
                bajas=3 - victorias, euros=pago)
        self.st().fama = max(0, int(self.st().fama or 0) - 1)
        return tr("Los cuatreros se llevan parte del ganado: la granja tarda en recuperarse.")

    def jabalies(self):
        p = self.p
        if not self.si():
            return ""
        if not self._granja():
            return tr("Los jabalíes entran en las fincas: necesitas una granja en Villaseca para espantarlos.")
        if not self._listo("jabali"):
            return tr("Los jabalíes ya han pasado por la granja hoy; no vuelven hasta mañana.")
        self._horas(2)
        self._marcar("jabali")
        ok, texto = self._pelear(
            "jabali", 31,
            tr("Abates a los jabalíes: vendes la carne en la taberna por {euros}."),
            tr("Un jabalí te embiste y se ceba con la cosecha antes de huir."))
        self._son("golpe")
        if ok:
            euros = 280 + int(self._ruido(32).uniform(0, 140))
            self._cobrar(euros)
            return texto.format(euros=euros)
        # se come una cama del huerto, si el huerto existe
        perdida = ""
        huerto = getattr(p.sis, "huerto", None) if hasattr(p, "sis") else None
        if huerto is not None and hasattr(huerto, "_camas"):
            for cama in huerto._camas():
                if cama.get("cultivo"):
                    cama.clear()
                    cama["cultivo"] = None
                    perdida = tr(" Además, se han comido lo sembrado en un bancal del huerto.")
                    break
        return texto + perdida

    def patrulla_forestal(self):
        p = self.p
        if not self.si():
            return ""
        if not self._listo("poachers"):
            return tr("Los furtivos cambian de monte cada dos días: hoy no hay rastro fresco.")
        self._horas(3)
        self._marcar("poachers")
        ok, texto = self._pelear(
            "poachers", 41,
            tr("Sorprendes a los furtivos con las piezas: la confederación te paga {euros}."),
            tr("Los furtivos te reciben a tiros y te obligan a retirarte."))
        self._son("golpe")
        if ok:
            euros = 320 + int(self._ruido(42).uniform(0, 160))
            self._pagar_legal(euros)
            self.st().poachers = int(self.st().poachers or 0) + 1
            self.st().fama = int(self.st().fama or 0) + 1
            return texto.format(euros=euros)
        self._delito(0, "")
        return texto

    def persecucion_rural(self):
        p = self.p
        if not self.si():
            return ""
        if not getattr(p.j, "veh", None):
            return tr("Para perseguir a los ladrones por la carretera necesitas un vehículo.")
        if not self._listo("persecucion"):
            return tr("Hoy ya has peinado la carretera; los ladrones cambian de hora cada día.")
        self._horas(1)
        self._marcar("persecucion")
        prob = 0.4 + float(p.j.hab.get("conduccion", 0.0)) / 100.0
        prob = max(0.15, min(0.9, prob))
        self._son("golpe")
        if self._ruido(51).random() < prob:
            euros = 450 + int(self._ruido(52).uniform(0, 200))
            self._pagar_legal(euros)
            self.st().fama = int(self.st().fama or 0) + 1
            return tr("Alcanzas a los ladrones en el cruce y recuperas la carga: {euros} de recompensa.").format(euros=euros)
        self._herir(8 + int(self._ruido(53).uniform(4, 14)))
        return tr("Los ladrones te sacan de la carretera: el coche queda tocado y tú, magullado.")

    def guerra_finca(self):
        p = self.p
        if not self.si():
            return ""
        if len(self._gente()) < 2:
            return tr("Para tomar una finca necesitas al menos dos hombres de tu banda.")
        if not self._listo("finca"):
            return tr("La finca que has tomado no se puede disputar otra vez hasta dentro de una semana.")
        self._horas(4)
        self._marcar("finca")
        victorias = 0
        for ronda in range(3):
            ok, _ = self._pelear(
                "finca", 61 + ronda,
                tr("Tu gente aguanta la ronda {n}."),
                tr("La gente de la finca os para en la ronda {n}."))
            if ok:
                victorias += 1
        self._son("golpe")
        if victorias >= 2:
            self.st().fincas = int(self.st().fincas or 0) + 1
            self.st().fama = int(self.st().fama or 0) + 3
            return tr("La finca es tuya: tus hombres se quedan de guardia y te pagarán {euros} al día.").format(
                euros=120)
        # si pierde, pierde un hombre de la banda
        gente = self._gente()
        if gente:
            gente[0]["baja"] = True
        return tr("La finca aguanta el asalto: pierdes a un hombre de la banda y vuelves con lo puesto.")

    # ------------------------------------------------------------------ paso del día
    def _al_dia(self, dia=None):
        if not self.si():
            return
        fincas = int(self.st().fincas or 0)
        if fincas:
            self._pagar_legal(fincas * 120)

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        return tr("Campo: {robos} robos de ganado, {defensas} defensas, {poachers} furtivos, {fincas} fincas, fama {fama}.").format(
            robos=int(st.robos or 0), defensas=int(st.defensas or 0), poachers=int(st.poachers or 0),
            fincas=int(st.fincas or 0), fama=int(st.fama or 0))

    def opciones_menu(self):
        if not self.si():
            return []
        return [Opcion(tr("Conflictos del campo"), self.menu,
                       ayuda=tr("Robos de ganado, defensa de la granja, jabalíes, furtivos, persecuciones y fincas."))]

    def menu(self):
        p = self.p

        def decir(fn):
            def f():
                t = fn()
                if t:
                    p.app.decir(t, True)
                m.refrescar(False)
            return f

        def opciones():
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo va tu historial en el campo. Intro lo vuelve a leer."))]
            lista.append(Opcion(tr("Robar ganado de noche"), decir(self.robar_ganado),
                                ayuda=tr("Solo de noche. Dinero rápido, pero los guardas pegan y la policía apunta.")))
            lista.append(Opcion(tr("Defender la granja de los cuatreros"), decir(self.defender_granja),
                                ayuda=tr("Tres rondas de pelea; si aguantas, el seguro paga.")))
            lista.append(Opcion(tr("Espantar a los jabalíes"), decir(self.jabalies),
                                ayuda=tr("Si pierdes, se comen lo sembrado en un bancal del huerto.")))
            lista.append(Opcion(tr("Patrullar el monte contra los furtivos"), decir(self.patrulla_forestal),
                                ayuda=tr("La confederación paga por cada redada con éxito.")))
            lista.append(Opcion(tr("Perseguir ladrones por la carretera"), decir(self.persecucion_rural),
                                ayuda=tr("Necesitas un vehículo y algo de conducción.")))
            lista.append(Opcion(tr("Tomar una finca con la banda"), decir(self.guerra_finca),
                                ayuda=tr("Necesitas al menos dos hombres; la finca deja un ingreso diario.")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Conflictos del campo"), opciones)
        p.app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("campo_conflictos", tr("Conflictos del campo"),
                  tr("Con sí, que es lo de serie, en la granja puedes robar ganado de noche, defenderla de los cuatreros, espantar jabalíes, patrullar contra los furtivos, perseguir ladrones por la carretera y tomar fincas con tu banda. Con no, la opción desaparece."))]