"""Delitos del campo y agroeconomía sucia: protección, sabotajes, seguros, subvenciones, agua, químicos y lavado (1.8.8).

- Cobrar protección a los pequeños agricultores, sabotear el riego del vecino, envenenar el pienso del rival,
  quemar un almacén, ocupar tierras con la banda.
- Fraude al seguro de la granja, subvenciones infladas, robo de agua, cosecha con químico prohibido y lavado
  de dinero negro a través de la explotación.
- Sobornar al inspector deja unos días de impunidad: los fallos no suman estrellas ni multa mientras dura.
- Todo pasa por la capacidad «delitos» en servidores (sistema campo_crimen); el dinero se justifica con
  contenido.ingreso(p, "bajos_fondos", ...). Sin conexión funciona igual. Se apaga con la opción «Delitos del campo».
"""
import random

from . import contenido
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

ESPERA = {
    "proteccion": 1,
    "riego": 2,
    "pienso": 2,
    "almacen": 3,
    "seguro": 7,
    "subvencion": 7,
    "agua": 1,
    "quimico": 2,
    "lavado": 7,
    "tierra": 7,
    "soborno": 1,
}

RIVAL = {
    "proteccion": 1.4,
    "riego": 1.6,
    "pienso": 1.8,
    "almacen": 2.3,
    "tierra": 2.6,
}

COSTE_QUIMICO = 60
COSTE_SOBORNO = 200


@registrar
class CampoCrimen(Subsistema):
    nombre = "campo_crimen"

    # ------------------------------------------------------------------ básicos
    def si(self):
        try:
            activo = self.p.cfg["campo_crimen"] is not False
        except (KeyError, TypeError):
            activo = True
        return activo and contenido.permite(self.p, "campo_crimen")

    def st(self):
        return self.j.campo_crimen

    def _granja(self):
        mv = getattr(self.j, "mundo_vida", None)
        return bool(getattr(mv, "granja", False))

    def _gente(self):
        return [g for g in (getattr(self.j, "banda_gente", None) or []) if not g.get("baja")]

    def _ruido(self, sal):
        return random.Random(int(self.p.dia) * 10009 + int(self.p.reloj) * 43 + int(sal))

    def _horas(self, h):
        if hasattr(self.p, "pasar_horas"):
            self.p.pasar_horas(float(h))

    def _fuerza(self):
        p = self.p
        f = 1.0 + float(p.j.hab.get("punteria", 0.0)) / 25.0
        arma = getattr(p.j, "arma", "punos") or "punos"
        if arma != "punos":
            datos = (getattr(p.j, "armas", None) or {}).get(arma) or {}
            f += 1.4 if int(datos.get("cargador", 0) or 0) + int(datos.get("reserva", 0) or 0) > 0 else 0.6
        f += min(3, len(self._gente())) * 0.45
        return f

    def _listo(self, clave):
        ultimo = int((self.st().ultima or {}).get(clave, -999))
        return int(self.p.dia) - ultimo >= ESPERA[clave]

    def _marcar(self, clave):
        st = self.st()
        st.ultima = dict(st.ultima or {})
        st.ultima[clave] = int(self.p.dia)

    def _protegido(self):
        return int(self.st().protegido_hasta or -1) >= int(self.p.dia)

    def _herir(self, dano):
        p = self.p
        p.j.salud = max(0.0, float(p.j.salud) - float(dano))
        hasta = int(p.dia) * 1440 + int(p.reloj) + 240
        if p.j.salud <= 0.0:
            p.j.salud = 5.0
            hasta += 480
        p.j.lesion = {"id": "herida", "hasta": hasta}

    def _manchar(self, puntos):
        if self._protegido():
            return
        self.p.j.estrellas = min(5, max(0, int(getattr(self.p.j, "estrellas", 0) or 0)) + int(puntos))

    def _multa(self, cantidad):
        if self._protegido():
            return False
        self.p.pagar(int(cantidad))
        return True

    def _cobrar(self, cantidad, delito=True):
        n = int(round(cantidad))
        if n <= 0:
            return 0
        self.p.dar_dinero(n)
        if delito:
            self.st().sucio = int(self.st().sucio or 0) + n
            contenido.ingreso(self.p, "bajos_fondos", n)
        return n

    def _pelear(self, clave, sal):
        prob = 0.45 + (self._fuerza() - RIVAL[clave]) * 0.12
        return self._ruido(sal).random() < max(0.1, min(0.9, prob))

    # ------------------------------------------------------------------ delitos
    def cobrar_proteccion(self):
        if not self.si():
            return ""
        if not self._listo("proteccion"):
            return tr("Ya has pasado por los huertos hoy: los agricultores no vuelven a pagar el mismo día.")
        self._horas(2)
        self._marcar("proteccion")
        if self._pelear("proteccion", 11):
            euros = self._cobrar(160 + self._ruido(12).uniform(0, 180))
            self.st().proteccion = int(self.st().proteccion or 0) + 1
            self._manchar(0)
            return tr("Recoges la protección de los huertos: {euros}.").format(euros=euros)
        self._herir(9)
        self._manchar(1)
        return tr("Los agricultores te esperan con horcas: te llevas un golpe y se acabó el cobro.")

    def sabotear_riego(self):
        if not self.si():
            return ""
        if not self._listo("riego"):
            return tr("El riego del vecino ya está destrozado; tardará un par de días en volver a interesar.")
        self._horas(2)
        self._marcar("riego")
        if self._pelear("riego", 21):
            euros = self._cobrar(220 + self._ruido(22).uniform(0, 180))
            self.st().sabotajes = int(self.st().sabotajes or 0) + 1
            return tr("Cortas las acequias de la finca rival y te pagan {euros} por el sabotaje.").format(euros=euros)
        self._herir(8)
        self._manchar(1)
        return tr("Un guarda te sorprende junto a la acequia: sueltas la herramienta y escapas con un golpe.")

    def envenenar_pienso(self):
        if not self.si():
            return ""
        if not self._listo("pienso"):
            return tr("El pienso envenenado se nota demasiado; espera un par de días antes de repetir.")
        self._horas(2)
        self._marcar("pienso")
        if self._pelear("pienso", 31):
            euros = self._cobrar(240 + self._ruido(32).uniform(0, 200))
            self.st().venenos = int(self.st().venenos or 0) + 1
            self._manchar(1)
            return tr("El pienso del rival cae enfermo a la mañana siguiente y cobras {euros}.").format(euros=euros)
        self._herir(10)
        self._manchar(2)
        return tr("El ganadero te pilla con el saco en la mano: pelea y denuncia.")

    def quemar_almacen(self):
        if not self.si():
            return ""
        if not self._listo("almacen"):
            return tr("El almacén quemado sigue en el centro de la comarca: mejor no volver por allí en unos días.")
        self._horas(3)
        self._marcar("almacen")
        if self._pelear("almacen", 41):
            euros = self._cobrar(520 + self._ruido(42).uniform(0, 320))
            self.st().incendios = int(self.st().incendios or 0) + 1
            self._manchar(2)
            return tr("El almacén arde hasta los cimientos y el encargo te deja {euros}.").format(euros=euros)
        self._herir(14)
        self._manchar(2)
        self._multa(250)
        return tr("La ronda de bomberos llega antes de tiempo: sales chamuscado y con la denuncia encima.")

    def fraude_seguro(self):
        if not self.si():
            return ""
        if not self._granja():
            return tr("Para cobrar un seguro agrícola necesitas tu granja de Villaseca.")
        if not self._listo("seguro"):
            return tr("El inspector de seguros ya ha pasado por la granja esta semana: espera siete días.")
        self._horas(4)
        self._marcar("seguro")
        if self._ruido(51).random() < 0.68:
            euros = self._cobrar(420 + self._ruido(52).uniform(0, 260))
            self.st().seguros = int(self.st().seguros or 0) + 1
            return tr("Declaras una helada que nunca llegó y el seguro paga {euros}.").format(euros=euros)
        self._manchar(1)
        self._multa(220)
        return tr("El perito descubre la trampa: devuelves la prima y te queda la denuncia.")

    def subvencion_fraudulenta(self):
        if not self.si():
            return ""
        if not self._listo("subvencion"):
            return tr("Las ayudas de la confederación se reparten una vez por semana; vuelve más adelante.")
        self._horas(3)
        self._marcar("subvencion")
        if self._ruido(61).random() < 0.65:
            euros = self._cobrar(600 + self._ruido(62).uniform(0, 420))
            self.st().subvenciones = int(self.st().subvenciones or 0) + 1
            return tr("Declaras más hectáreas de las que tienes y la subvención te ingresa {euros}.").format(euros=euros)
        self._manchar(1)
        self._multa(320)
        return tr("La auditoría cruza los padrones y te exige devolver la ayuda con recargo.")

    def robar_agua(self):
        if not self.si():
            return ""
        if not self._listo("agua"):
            return tr("El cauce ya está vacío por hoy; mañana vuelve a correr el agua.")
        self._horas(1)
        self._marcar("agua")
        if self._ruido(71).random() < 0.78:
            euros = self._cobrar(140 + self._ruido(72).uniform(0, 130))
            self.st().aguas = int(self.st().aguas or 0) + 1
            return tr("Desvías el agua del cauce comunal y la vendes a los huertos: {euros}.").format(euros=euros)
        self._manchar(1)
        self._multa(120)
        return tr("El guarda de la acequia te ve abrir la compuerta y te denuncia.")

    def quimico_prohibido(self):
        if not self.si():
            return ""
        p = self.p
        seca = getattr(p, "parcela", None)
        pa = seca() if callable(seca) else {}
        if int(pa.get("kg", 0) or 0) <= 0:
            return tr("No tienes cosecha tuya en la parcela para tratarla con químico prohibido.")
        if not self._listo("quimico"):
            return tr("La cosecha ya lleva su dosis; espera un par de días antes de volver a fumigar.")
        if not p.pagar(COSTE_QUIMICO):
            return ""
        self._horas(2)
        self._marcar("quimico")
        antes = int(pa.get("kg", 0) or 0)
        pa["kg"] = antes + max(1, antes // 4)
        self.st().quimicos = int(self.st().quimicos or 0) + 1
        if self._ruido(81).random() < 0.3:
            self._manchar(1)
            self._multa(260)
            return tr("El químico prohibido da más kilos ({n}), pero el control sanitario lo detecta y te multa.").format(
                n=int(pa["kg"]) - antes)
        return tr("El químico prohibido engorda la cosecha: ganas {n} kilos extra.").format(n=int(pa["kg"]) - antes)

    def lavar_dinero(self):
        if not self.si():
            return ""
        if not self._listo("lavado"):
            return tr("La explotación ya ha cuadrado las cuentas esta semana; vuelve dentro de siete días.")
        self._horas(4)
        self._marcar("lavado")
        if self._ruido(91).random() < 0.72:
            euros = self._cobrar(300 + self._ruido(92).uniform(0, 420))
            self.st().lavados = int(self.st().lavados or 0) + 1
            return tr("Metes dinero negro en las cuentas de la explotación y te quedas {euros} de comisión.").format(euros=euros)
        self._manchar(1)
        self._multa(300)
        return tr("Hacienda ve facturas de la explotación que no cuadran con el campo y te pilla.")

    def ocupar_tierra(self):
        if not self.si():
            return ""
        if len(self._gente()) < 2:
            return tr("Para ocupar tierras ajenas necesitas al menos dos hombres de tu banda.")
        if not self._listo("tierra"):
            return tr("La tierra ocupada sigue en manos de la banda; no puede haber otro desalojo hasta la semana que viene.")
        self._horas(4)
        self._marcar("tierra")
        if self._pelear("tierra", 101):
            euros = self._cobrar(480 + self._ruido(102).uniform(0, 300))
            self.st().tierras = int(self.st().tierras or 0) + 1
            self._manchar(2)
            return tr("Tus hombres levantan la alambrada y ocupan la tierra: la vendes por {euros}.").format(euros=euros)
        gente = self._gente()
        if gente:
            gente[0]["baja"] = True
        self._manchar(1)
        return tr("Los dueños y sus jornaleros aguantan el asalto: pierdes a un hombre de la banda.")

    def sobornar_inspeccion(self):
        if not self.si():
            return ""
        if not self._listo("soborno"):
            return tr("Al inspector ya le has pagado hoy; no se puede sobornar dos veces el mismo día.")
        if not self.p.pagar(COSTE_SOBORNO):
            return ""
        self._horas(1)
        self._marcar("soborno")
        st = self.st()
        st.sobornos = int(st.sobornos or 0) + 1
        st.protegido_hasta = max(int(st.protegido_hasta or -1), int(self.p.dia) + 7)
        return tr("Sobornas al inspector de la confederación: durante siete días hará la vista gorda con tus delitos.")

    # ------------------------------------------------------------------ textos y menús
    def estado_txt(self):
        st = self.st()
        prote = tr("protegido hasta el día {d}").format(d=int(st.protegido_hasta or 0)) if self._protegido() else tr("sin protección")
        return tr("Delitos del campo: {p} protecciones, {s} sabotajes, {v} venenos, {i} incendios, {seg} seguros, {sub} subvenciones, {a} aguas, {t} tierras. Dinero negro: {sucio}. {prote}.").format(
            p=int(st.proteccion or 0), s=int(st.sabotajes or 0), v=int(st.venenos or 0), i=int(st.incendios or 0),
            seg=int(st.seguros or 0), sub=int(st.subvenciones or 0), a=int(st.aguas or 0), t=int(st.tierras or 0),
            sucio=int(st.sucio or 0), prote=prote)

    def opciones_movil(self, Opcion_):
        if not self.si():
            return []
        return [Opcion_(tr("Delitos del campo"), self.menu,
                        ayuda=tr("Protección, sabotajes, seguros, subvenciones, agua, químicos, lavado y tierras."))]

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
            lista = [Opcion(lambda: self.estado_txt(), ayuda=tr("Cómo va tu historial de delitos del campo."))]
            lista.append(Opcion(tr("Cobrar la protección a los huertos"), decir(self.cobrar_proteccion),
                                ayuda=tr("Una vez al día. Si te pillan, golpe y estrella.")))
            lista.append(Opcion(tr("Sabotear el riego del vecino"), decir(self.sabotear_riego),
                                ayuda=tr("Cortar las acequias de la finca rival por un encargo.")))
            lista.append(Opcion(tr("Envenenar el pienso del rival"), decir(self.envenenar_pienso),
                                ayuda=tr("Dejar enfermo al ganado de otra finca y cobrar.")))
            lista.append(Opcion(tr("Quemar un almacén"), decir(self.quemar_almacen),
                                ayuda=tr("El encargo más peligroso: mucha paga, mucha estrella si falla.")))
            lista.append(Opcion(tr("Fraude al seguro de la granja"), decir(self.fraude_seguro),
                                ayuda=tr("Necesitas tu granja. Una vez por semana.")))
            lista.append(Opcion(tr("Cobrar una subvención inflada"), decir(self.subvencion_fraudulenta),
                                ayuda=tr("Declarar más hectáreas de las que tienes.")))
            lista.append(Opcion(tr("Robar agua del cauce comunal"), decir(self.robar_agua),
                                ayuda=tr("Desviar el agua y venderla a los huertos.")))
            lista.append(Opcion(tr("Fumigar la cosecha con químico prohibido"), decir(self.quimico_prohibido),
                                ayuda=tr("Necesitas cosecha en tu parcela. Da más kilos, pero el control puede multarte.")))
            lista.append(Opcion(tr("Lavar dinero con la explotación"), decir(self.lavar_dinero),
                                ayuda=tr("Meter dinero negro en las cuentas del campo y cobrar comisión.")))
            lista.append(Opcion(tr("Ocupar tierra con la banda"), decir(self.ocupar_tierra),
                                ayuda=tr("Necesitas al menos dos hombres. Vender la tierra ocupada.")))
            lista.append(Opcion(tr("Sobornar al inspector: 200 euros"), decir(self.sobornar_inspeccion),
                                ayuda=tr("Siete días en que los fallos no suman estrellas ni multa.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return lista
        m = Menu(app, tr("Delitos del campo"), ops)
        app.abrir(m)
        return m


def opciones(si_no):
    return [si_no("campo_crimen", tr("Delitos del campo"),
                  tr("Con sí, que es lo de serie, en el móvil puedes cobrar protección, sabotear riegos, envenenar piensos, quemar almacenes, cometer fraude al seguro, inflar subvenciones, robar agua, fumigar con químico prohibido, lavar dinero, ocupar tierras con la banda y sobornar al inspector. Con no, la opción desaparece."))]