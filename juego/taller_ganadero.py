"""El taller ganadero: curtir despojos en cuero, recoger plumas de las aves, tejer lana y venderlo en la cooperativa.

Módulo nuevo con opciones propias en el menú de la granja; también en el móvil (El campo). Todo depende de
ganaderia.py y de la granja comprada, y respeta contenido.permite(..., "vida") para servidores.
"""
from . import contenido, ganaderia
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("taller_ganadero", {
    "despojos_por_cuero": 8.0,
    "precio_cuero": 9.0,
    "precio_pluma": 0.35,
    "lana_por_tejido": 4.0,
    "precio_tejido": 14.0,
    "horas_curtir": 2.0,
    "horas_tejer": 1.0,
    "plumas_ave": 0.05,
}, {
    "frases_sin_despojos": ["No tienes despojos suficientes para curtir un cuero."],
    "frases_curtir": ["Curtes un cuero con {n} kilos de despojos y lo guardas en el taller."],
    "frases_sin_plumas": ["Hoy ya has recogido las plumas del corral."],
    "frases_plumas": ["Recoges {n} plumas de tus aves."],
    "frases_sin_lana": ["No tienes lana suficiente para tejer."],
    "frases_tejer": ["Tejes una madeja con {n} kilos de lana."],
    "frases_sin_genero": ["No tienes nada del taller que vender."],
    "frases_vender": ["Vendes {lista} en la cooperativa por {euros}."],
})


@registrar
class TallerGanadero(Subsistema):
    nombre = "taller_ganadero"

    def conectar(self, eventos):
        pass

    def si(self):
        return bool(self.p.cfg["taller_ganadero"]) and bool(self.p.cfg["ganaderia"]) and contenido.permite(self.p, "taller_ganadero")

    def activa(self):
        return self.si() and self.p.sis.ganaderia.activa()

    def st(self):
        return self.p.j.taller_ganadero

    def _stat(self, k, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[k] = int(st.stats.get(k, 0) or 0) + int(n)

    def _aves(self):
        g = self.p.sis.ganaderia.st()
        total = 0
        for k in ("gallina", "pato", "ganso", "pavo", "codorniz", "conejo"):
            total += int(g.rebano.get(k, {}).get("adultos", 0) or 0)
        return total

    def curtir(self):
        p, st = self.p, self.st()
        if not self.activa():
            return ""
        g = p.sis.ganaderia.st()
        kilos = max(0.0, float(g.despojos.get("vaca", 0) or 0))
        if kilos < float(AJ("despojos_por_cuero")):
            return AJ.frase("frases_sin_despojos")
        g.despojos["vaca"] = round(kilos - float(AJ("despojos_por_cuero")), 2)
        p.pasar_horas(float(AJ("horas_curtir")))
        st.cueros = int(st.cueros or 0) + 1
        self._stat("cueros")
        return AJ.frase("frases_curtir", n=AJ("despojos_por_cuero"))

    def recoger_plumas(self):
        p, st = self.p, self.st()
        if not self.activa():
            return ""
        if int(st.ultima_pluma) >= 0 and int(st.ultima_pluma) == int(p.dia):
            return AJ.frase("frases_sin_plumas")
        aves = self._aves()
        n = max(1, int(round(aves * float(AJ("plumas_ave"))))) if aves > 0 else 0
        if n <= 0:
            return AJ.frase("frases_sin_plumas")
        st.ultima_pluma = int(p.dia)
        st.plumas = int(st.plumas or 0) + n
        self._stat("plumas", n)
        return AJ.frase("frases_plumas", n=n)

    def tejer(self):
        p, st = self.p, self.st()
        if not self.activa():
            return ""
        g = p.sis.ganaderia.st()
        lana = float(g.productos.get("oveja", 0) or 0)
        if lana < float(AJ("lana_por_tejido")):
            return AJ.frase("frases_sin_lana")
        g.productos["oveja"] = round(lana - float(AJ("lana_por_tejido")), 2)
        p.pasar_horas(float(AJ("horas_tejer")))
        st.tejidos = int(st.tejidos or 0) + 1
        self._stat("tejidos")
        return AJ.frase("frases_tejer", n=AJ("lana_por_tejido"))

    def valor(self):
        st = self.st()
        return (int(st.cueros or 0) * float(AJ("precio_cuero")) + int(st.plumas or 0) * float(AJ("precio_pluma"))
                + int(st.tejidos or 0) * float(AJ("precio_tejido")))

    def vender(self):
        p, st = self.p, self.st()
        if not self.activa():
            return ""
        if not (int(st.cueros or 0) or int(st.plumas or 0) or int(st.tejidos or 0)):
            return AJ.frase("frases_sin_genero")
        importe = int(round(self.valor()))
        piezas = []
        if st.cueros: piezas.append(tr("{n} cueros").format(n=st.cueros))
        if st.plumas: piezas.append(tr("{n} plumas").format(n=st.plumas))
        if st.tejidos: piezas.append(tr("{n} tejidos").format(n=st.tejidos))
        st.cueros, st.plumas, st.tejidos = 0, 0, 0
        contenido.ingreso(p, "vida", importe)
        p.dar_dinero(importe)
        self._stat("euros", importe)
        return AJ.frase("frases_vender", lista=", ".join(piezas), euros=euros(importe))

    def resumen(self):
        st = self.st()
        return tr("cueros {c}, plumas {p}, tejidos {t}").format(c=int(st.cueros or 0), p=int(st.plumas or 0), t=int(st.tejidos or 0))

    def menu(self, refrescar=None):
        p, app = self.p, self.p.app
        m = None

        def accion(fn):
            def hacer():
                t = fn()
                if t:
                    app.decir(t, True)
                if refrescar:
                    refrescar()
                else:
                    m.refrescar(False)
            return hacer

        def ops():
            return [
                Opcion(tr("El taller ganadero: {r}").format(r=self.resumen()), lambda: None),
                Opcion(tr("Curtir un cuero: {n} kg de despojos").format(n=AJ("despojos_por_cuero")), accion(self.curtir),
                       ayuda=tr("Convierte los despojos del sacrificio en pieles curtidas que vende la cooperativa.")),
                Opcion(tr("Recoger plumas del corral"), accion(self.recoger_plumas),
                       ayuda=tr("Una vez al día: plumas de gallinas, patos, gansos, pavos, codornices y conejos.")),
                Opcion(tr("Tejer lana: {n} kg").format(n=AJ("lana_por_tejido")), accion(self.tejer),
                       ayuda=tr("Convierte la lana de las ovejas en madejas de tejido.")),
                Opcion(tr("Vender lo del taller: {e}").format(e=euros(int(round(self.valor())))), accion(self.vender),
                       ayuda=tr("Vende en la cooperativa los cueros, plumas y tejidos que tengas.")),
                Opcion(tr("Volver"), lambda: (app.cerrar(m), refrescar() if refrescar else None)),
            ]
        m = Menu(app, tr("Taller ganadero"), ops)
        app.abrir(m)
        return m

    def opciones_granja(self, Opcion_, refrescar=None):
        if not self.activa():
            return []
        return [Opcion_(lambda: tr("El taller ganadero: {r}").format(r=self.resumen()), lambda: self.menu(refrescar),
                        ayuda=tr("Curtir pieles, recoger plumas, tejer lana y vender los productos en la cooperativa."))]

    def opciones_campo(self, Opcion_):
        if not self.activa():
            return []
        return [Opcion_(lambda: self.resumen(), ayuda=tr("Tu taller ganadero: se trabaja en la granja."))]
