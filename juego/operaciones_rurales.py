"""Las operaciones y emergencias del campo: incendios, riadas, rescates, operativos contra vertidos, mataderos
clandestinos, talleres de aceite adulterado, peleas de animales, cuatreros, cordones sanitarios e inspecciones.

- En la cooperativa del campo aparece «Operaciones y emergencias del campo». Cada operación cuesta horas, tiene su
  espera, una probabilidad de salir bien (si sale, pagas del seguro o de la administración con su ingreso legal auditado
  y suben tu prestigio entre los vecinos y en la cooperativa; si sale mal, acabas herido y sin paga).
- Los datos están en evolucion.json (operaciones_rurales) con su formulario en el editor. Va con la capacidad «vida»
  y se puede jugar en línea con la vida diaria encendida.
Subsistema p.sis.operaciones_rurales; estado en j.operaciones_rurales (estado_operaciones_rurales.py).
"""
import random

from . import contenido
from . import trabajos_mundo as TM
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AZAR = random.Random()


def operaciones_de(datos):
    return [dict(x) for x in (datos.get("operaciones_rurales") or [])
            if isinstance(x, dict) and x.get("id") and x.get("nombre") and x.get("exito") and x.get("fallo")]


@registrar
class OperacionesRurales(Subsistema):
    nombre = "operaciones_rurales"

    def si(self):
        return bool(self.p.cfg["operaciones_rurales"]) and contenido.permite(self.p, "operaciones_rurales")

    def st(self):
        return self.p.j.operaciones_rurales

    def operaciones(self):
        return operaciones_de(self.p.datos)

    def operacion(self, ident):
        return next((x for x in self.operaciones() if x.get("id") == ident), None)

    def _stat(self, que, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[que] = int(st.stats.get(que, 0) or 0) + int(n)

    def puedo(self, ident):
        x = self.operacion(ident)
        if not x or not self.si():
            return 0
        cada = max(1, int(x.get("cada", 1) or 1))
        ultimo = int((self.st().ultima or {}).get(ident, -9999) or -9999)
        return max(0, cada - (int(self.p.dia) - ultimo))

    def hacer(self, ident, azar=AZAR):
        p, x = self.p, self.operacion(ident)
        if not self.si() or not x:
            return False
        falta = self.puedo(ident)
        if falta > 0:
            p.decir(tr("{nombre} no vuelve a tocar hasta dentro de {dias} días.").format(nombre=x["nombre"], dias=falta), True)
            return False
        p.pasar_horas(float(x.get("horas", 0) or 0))
        st = self.st()
        if not isinstance(st.ultima, dict):
            st.ultima = {}
        st.ultima[ident] = int(p.dia)
        self._stat("salidas")
        probabilidad = float(x.get("exito_pct", 50) or 50)
        if azar.random() * 100.0 < probabilidad:
            premio = int(round(float(x.get("premio", 0) or 0)))
            if premio > 0:
                contenido.ingreso(p, "vida", premio)
                p.j.banco += premio
            ciud = float(x.get("ciudadania", 0) or 0)
            if ciud:
                p.cambiar_ciudadania(ciud)
            prest = int(x.get("prestigio", 0) or 0)
            if prest and p.sis.campo_vida.si():
                p.sis.campo_vida.prestigio(prest)
            rep = int(x.get("reputacion", 0) or 0)
            if rep:
                p.cambiar_reputacion(rep)
            self._stat("logros")
            p.decir(str(x["exito"]), True)
            if premio > 0:
                p.decir(tr("Cobras {euros} de la administración o el seguro.").format(euros=euros(premio)), True)
            return True
        herida = float(x.get("herida", 0) or 0)
        if herida > 0:
            p.j.salud = max(10.0, float(p.j.salud) - herida)
        p.cambiar_animo(-4)
        self._stat("fallos")
        p.decir(str(x["fallo"]), True)
        if herida > 0:
            p.decir(tr("Acabas con {puntos} puntos menos de salud.").format(puntos=int(herida)), True)
        return True

    def opciones_lugar(self, l):
        if not self.si() or l is None or TM.campo_de(l) is None or not self.operaciones():
            return []
        return [Opcion(tr("Operaciones y emergencias del campo"), lambda: self._menu(), callado=True,
                        ayuda=tr("Incendios, riadas, rescates, operativos contra vertidos y mataderos clandestinos, peleas de animales, cuatreros e inspecciones. Si sale bien cobras y sube tu prestigio; si sale mal, acabas herido."))]

    def _menu(self):
        app = self.p.app

        def hacer(ident):
            res = self.hacer(ident)
            if m is not None:
                m.refrescar(False)
            return res

        def ops():
            res = []
            for x in self.operaciones():
                etiqueta = tr("{nombre} · éxito {e}% · {a} €").format(
                    nombre=x["nombre"], e=int(float(x.get("exito_pct", 0) or 0)), a=int(x.get("premio", 0) or 0))
                falta = self.puedo(x["id"])
                if falta > 0:
                    etiqueta += tr(" · vuelve en {dias} días").format(dias=falta)
                    res.append(Opcion(etiqueta, lambda: None, ayuda=str(x.get("ayuda", ""))))
                else:
                    res.append(Opcion(etiqueta, lambda ident=x["id"]: hacer(ident), callado=True,
                                      ayuda=str(x.get("ayuda", ""))))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de la cooperativa.")))
            return res

        m = Menu(app, tr("Operaciones y emergencias del campo"), ops)
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    return [si_no("operaciones_rurales", tr("Operaciones y emergencias del campo"),
                  tr("Con sí, que es lo de serie, en la cooperativa del campo tienes «Operaciones y emergencias del campo»: acudir a un incendio forestal o a una riada, rescatar a un perdido, retirar un árbol caído, acompañar operativos contra vertidos, mataderos clandestinos, aceite adulterado y peleas de animales, perseguir cuatreros, ayudar en un cordón sanitario o en una inspección. Cuestan horas y tienen su riesgo de acabar herido; si salen bien, cobras y suben tu prestigio entre los vecinos y en la cooperativa. Con no, no aparecen. En un servidor, con la vida diaria encendida."),
                  depende=D("campo_vida"))]