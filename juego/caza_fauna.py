"""Caza mayor del campo: jefes, lobos, rebaño y jauría (1.8.8).

- Perro de caza y caballo de monte: se compran una vez y mejoran el éxito de todas las cacerías y batidas.
- Pastoreo diario del rebaño: da lana cada día y puede traer una lobada; si la jauría defiende el rebaño cobras
  la recompensa de la confederación y abates lobos; si no, pierdes ovejas y sales herido.
- Batir el monte en busca de lobos y salir de batida con el perro para cobrar piezas de caza menor.
- Tres jefes (jabalí rey, lobo alfa y oso pardo): exigen puntería, arma cargada y espera de dos semanas;
  dejan un trofeo que se puede montar en casa para subir la fama.
- Todo el dinero legal pasa por contenido.ingreso(p, "vida", ...) y respeta la capacidad «vida» en servidores;
  sin conexión funciona igual. Se apaga con la opción «Caza mayor y jauría».
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

# Jefes: nivel mínimo de puntería, premio, daño si falla y rival para la probabilidad.
JEFES = (
    {"id": "jabali_rey", "nivel": 10, "premio": 900, "dano": 18, "rival": 2.4},
    {"id": "lobo_alfa", "nivel": 20, "premio": 1200, "dano": 22, "rival": 2.8},
    {"id": "oso_pardo", "nivel": 30, "premio": 1800, "dano": 28, "rival": 3.2},
)

PRECIO_PERRO = 250
PRECIO_CABALLO = 650
PRECIO_OVEJA = 70
PRECIO_TROFEO = 120
ESPERA_JEFE = 14


def nom_jefe(jid):
    return {"jabali_rey": tr("jabalí rey"), "lobo_alfa": tr("lobo alfa"), "oso_pardo": tr("oso pardo")}.get(jid, jid)


def _jefe(jid):
    return next((j for j in JEFES if j["id"] == jid), None)


@registrar
class CazaFauna(Subsistema):
    nombre = "caza_fauna"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["caza_fauna"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "caza_fauna")

    def st(self):
        return self.j.caza_fauna

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10037 + int(self.p.reloj) * 47 + int(sal))

    def _horas(self, h):
        if hasattr(self.p, "pasar_horas"):
            self.p.pasar_horas(float(h))

    def _arma_lista(self):
        p = self.p
        arma = getattr(p.j, "arma", "punos") or "punos"
        if arma == "punos":
            return False
        datos = (getattr(p.j, "armas", None) or {}).get(arma) or {}
        return int(datos.get("cargador", 0) or 0) + int(datos.get("reserva", 0) or 0) > 0

    def _fuerza(self, sal=0):
        p = self.p
        f = 0.8 + float(p.j.hab.get("punteria", 0.0)) / 40.0
        f += 1.0 if self._arma_lista() else 0.0
        if self.st().perro:
            f += 0.25
        if self.st().caballo:
            f += 0.15
        return f

    def _listo(self, clave, espera=1):
        ultimo = int((self.st().ultima or {}).get(clave, -999))
        return int(self.p.dia) - ultimo >= espera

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

    def _herir(self, dano):
        p = self.p
        p.j.salud = max(0.0, float(p.j.salud) - float(dano))
        hasta = int(p.dia) * 1440 + int(p.reloj) + 240
        if p.j.salud <= 0.0:
            p.j.salud = 5.0
            hasta += 480
        p.j.lesion = {"id": "herida", "hasta": hasta}

    def _pelear(self, rival, sal, base=0.35):
        prob = base + (self._fuerza(sal) - rival) * 0.15
        return self._ruido(sal).random() < max(0.08, min(0.92, prob))

    # ------------------------------------------------------------------ compras
    def comprar_perro(self):
        if not self.si():
            return ""
        if self.st().perro:
            return tr("Ya tienes un perro de caza.")
        if not self.p.pagar(PRECIO_PERRO):
            return ""
        self.st().perro = True
        return tr("Compras un perro de caza por {euros}: mejora las batidas, el pastoreo y la caza de jefes.").format(
            euros=PRECIO_PERRO)

    def comprar_caballo(self):
        if not self.si():
            return ""
        if self.st().caballo:
            return tr("Ya tienes un caballo de monte.")
        if not self.p.pagar(PRECIO_CABALLO):
            return ""
        self.st().caballo = True
        return tr("Compras un caballo de monte por {euros}: llegas antes a los recechos y aguantas mejor el campo.").format(
            euros=PRECIO_CABALLO)

    def comprar_oveja(self, n=1):
        if not self.si():
            return ""
        st = self.st()
        faltan = 60 - int(st.rebanio or 0)
        if faltan <= 0:
            return tr("El rebaño ya está completo: sesenta ovejas son muchas bocas.")
        n = max(1, min(int(n), faltan))
        coste = PRECIO_OVEJA * n
        if not self.p.pagar(coste):
            return ""
        st.rebanio = int(st.rebanio or 0) + n
        return tr("Compras {n} ovejas por {euros}. Ya tienes {total} en el rebaño.").format(
            n=n, euros=coste, total=int(st.rebanio))

    # ------------------------------------------------------------------ pastoreo y lobos
    def pastorear(self):
        if not self.si():
            return ""
        st = self.st()
        if int(st.rebanio or 0) <= 0:
            return tr("No tienes ovejas que pastorear: compra alguna en el mercado de ganado.")
        if not self._listo("pastorear"):
            return tr("Hoy ya has sacado el rebaño al monte; mañana toca volver.")
        self._horas(3)
        self._marcar("pastorear")
        ovejas = int(st.rebanio or 0)
        lana = self._pagar_legal(ovejas * 2.5)
        asusta = 0.30 - (0.10 if st.perro else 0.0)
        if self._ruido(11).random() >= asusta:
            st.pastoreos = int(st.pastoreos or 0) + 1
            return tr("Día tranquilo de pastoreo: vendes la lana del día por {euros}.").format(euros=lana)
        if self._pelear(1.9, 12):
            extra = self._pagar_legal(150)
            st.lobos = int(st.lobos or 0) + 1
            st.pastoreos = int(st.pastoreos or 0) + 1
            st.fama = int(st.fama or 0) + 1
            return tr("Una lobada baja al rebaño: {quien} la ahuyenta, abates un lobo y la confederación paga {euros}. Con la lana: {lana}.").format(
                quien=tr("el perro y tú") if st.perro else tr("tú"), euros=extra, lana=lana)
        pierde = min(ovejas, 1 + int(self._ruido(13).uniform(0, 2.99)))
        st.rebanio = ovejas - pierde
        self._herir(10)
        return tr("Los lobos entran al rebaño: pierdes {n} ovejas y sales mordido.").format(n=pierde)

    def batir_lobos(self):
        if not self.si():
            return ""
        if not self._arma_lista() and not self.st().perro:
            return tr("Para batir el monte en busca de lobos necesitas un arma cargada o un perro de caza.")
        if not self._listo("lobos"):
            return tr("Hoy ya has batido el monte; los lobos cambian de zona cada día.")
        self._horas(3)
        self._marcar("lobos")
        if self._pelear(2.0, 21, base=0.40):
            euros = self._pagar_legal(190 + self._ruido(22).uniform(0, 120))
            self.st().lobos = int(self.st().lobos or 0) + 1
            self.st().fama = int(self.st().fama or 0) + 1
            return tr("Bates el monte y abates un lobo: la confederación te paga {euros}.").format(euros=euros)
        self._herir(12)
        return tr("Los lobos te rodean en el monte: te muerden y tienes que retirarte.")

    def batida_perro(self):
        if not self.si():
            return ""
        if not self.st().perro:
            return tr("Para salir de batida con perro primero tienes que comprar uno.")
        if not self._listo("perro"):
            return tr("La batida de hoy ya está hecha; el perro descansa hasta mañana.")
        self._horas(2)
        self._marcar("perro")
        prob = 0.55 + float(self.p.j.hab.get("punteria", 0.0)) / 200.0
        if self._ruido(31).random() < min(0.92, prob):
            euros = self._pagar_legal(140 + self._ruido(32).uniform(0, 140))
            self.st().fama = int(self.st().fama or 0) + 1
            return tr("El perro levanta una pieza: la abates y la vendes por {euros}.").format(euros=euros)
        return tr("El perro sigue un rastro viejo y vuelve con las patas mojadas: hoy no hay pieza.")

    # ------------------------------------------------------------------ jefes y trofeos
    def cazar_jefe(self, jid):
        if not self.si():
            return ""
        j = _jefe(jid)
        if j is None:
            return ""
        p = self.p
        if not self._arma_lista():
            return tr("Para cazar a un jefe hace falta un arma cargada.")
        if float(p.j.hab.get("punteria", 0.0)) < j["nivel"]:
            return tr("Necesitas al menos {n} de puntería para seguir el rastro de {jefe}.").format(
                n=j["nivel"], jefe=nom_jefe(jid))
        if not self._listo("jefe:" + jid, ESPERA_JEFE):
            return tr("El rastro de {jefe} tarda dos semanas en volver a estar fresco.").format(jefe=nom_jefe(jid))
        self._horas(4)
        self._marcar("jefe:" + jid)
        if self._pelear(j["rival"], 100 + JEFES.index(j)):
            premio = self._pagar_legal(j["premio"] + self._ruido(110 + JEFES.index(j)).uniform(0, 150))
            st = self.st()
            trofeos = dict(st.trofeos or {})
            trofeos[jid] = int(trofeos.get(jid, 0) or 0) + 1
            st.trofeos = trofeos
            st.fama = int(st.fama or 0) + 3
            return tr("Abates a {jefe}: vendes la carne y la piel por {euros}. Te queda el trofeo para montar.").format(
                jefe=nom_jefe(jid), euros=premio)
        self._herir(j["dano"])
        return tr("{jefe} te ataca antes de que puedas disparar: sal con vida y vuelve otro día.").format(
            jefe=nom_jefe(jid).capitalize())

    def montar_trofeo(self, jid):
        if not self.si():
            return ""
        st = self.st()
        trofeos = dict(st.trofeos or {})
        if int(trofeos.get(jid, 0) or 0) <= 0:
            return tr("No tienes trofeos de {jefe} sin montar.").format(jefe=nom_jefe(jid))
        if not self.p.pagar(PRECIO_TROFEO):
            return ""
        trofeos[jid] = int(trofeos[jid]) - 1
        st.trofeos = trofeos
        st.montados = int(st.montados or 0) + 1
        st.fama = int(st.fama or 0) + 1
        return tr("Mandas disecar el trofeo de {jefe} por {euros}: preside tu casa y sube tu fama.").format(
            jefe=nom_jefe(jid), euros=PRECIO_TROFEO)

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        return tr("Caza mayor: rebaño de {ovejas}, lobos {lobos}, trofeos montados {montados}, fama {fama}. Perro: {perro}. Caballo: {caballo}.").format(
            ovejas=int(st.rebanio or 0), lobos=int(st.lobos or 0), montados=int(st.montados or 0),
            fama=int(st.fama or 0), perro=tr("sí") if st.perro else tr("no"), caballo=tr("sí") if st.caballo else tr("no"))

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Caza mayor y jauría"), self.menu,
                        ayuda=tr("Jefes de caza, lobos, rebaño, perro, caballo y trofeos."))]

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

        def jefes_ops(volver, hacer):
            return [Opcion(tr("{jefe}: premio {euros}, puntería {n}").format(
                               jefe=nom_jefe(j["id"]), euros=j["premio"], n=j["nivel"]),
                           hacer((lambda i=j["id"]: self.cazar_jefe(i))),
                           ayuda=tr("Caza mayor: dos semanas de espera por jefe, arma cargada y puntería suficiente."))
                    for j in JEFES]

        def trofeos_ops(volver, hacer):
            ops = []
            for j in JEFES:
                n = int((self.st().trofeos or {}).get(j["id"], 0) or 0)
                if n > 0:
                    ops.append(Opcion(tr("Montar un trofeo de {jefe}: {euros}").format(jefe=nom_jefe(j["id"]), euros=PRECIO_TROFEO),
                                      hacer((lambda i=j["id"]: self.montar_trofeo(i))),
                                      ayuda=tr("Tienes {n} sin montar. Sube la fama de cazador.").format(n=n)))
            return ops

        def ops():
            st = self.st()
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo van el rebaño, la jauría y los trofeos."))]
            if not st.perro:
                lista.append(Opcion(tr("Comprar un perro de caza: {euros}").format(euros=PRECIO_PERRO), decir(self.comprar_perro),
                                    ayuda=tr("Mejora el éxito de batidas, pastoreo y jefes, y ahuyenta a los lobos.")))
            if not st.caballo:
                lista.append(Opcion(tr("Comprar un caballo de monte: {euros}").format(euros=PRECIO_CABALLO), decir(self.comprar_caballo),
                                    ayuda=tr("Llegas antes a los recechos y aguantas mejor las cacerías duras.")))
            lista.append(Opcion(tr("Comprar una oveja: {euros}").format(euros=PRECIO_OVEJA), decir(lambda: self.comprar_oveja(1)),
                                ayuda=tr("Cada oveja da lana al pastorear, pero atrae a los lobos.")))
            lista.append(Opcion(tr("Pastorear el rebaño"), decir(self.pastorear),
                                ayuda=tr("Un día de pastoreo da lana. Puede venir una lobada: si ganas, recompensa.")))
            lista.append(Opcion(tr("Batir el monte en busca de lobos"), decir(self.batir_lobos),
                                ayuda=tr("Necesitas arma cargada o perro. Recompensa de la confederación.")))
            if st.perro:
                lista.append(Opcion(tr("Salir de batida con el perro"), decir(self.batida_perro),
                                    ayuda=tr("Caza menor con la ayuda del perro, una vez al día.")))
            lista.append(Opcion(tr("Cazar un jefe"), submenu(tr("¿A qué jefe sigues?"), jefes_ops),
                                ayuda=tr("Jabalí rey, lobo alfa u oso pardo: cada uno pide más puntería y deja trofeo.")))
            if any(int(v or 0) > 0 for v in (st.trofeos or {}).values()):
                lista.append(Opcion(tr("Montar un trofeo"), submenu(tr("¿Qué trofeo montas?"), trofeos_ops),
                                    ayuda=tr("Disecar un trofeo cuesta {euros} y sube la fama.").format(euros=PRECIO_TROFEO)))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Caza mayor y jauría"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("caza_fauna", tr("Caza mayor y jauría"),
                  tr("Con sí, que es lo de serie, en el móvil puedes comprar perro y caballo de monte, criar ovejas y pastorearlas, batir lobos, salir de batida con el perro, cazar tres jefes y montar sus trofeos. Con no, la opción desaparece."))]