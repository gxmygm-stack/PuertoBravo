"""Los delitos sucios del campo y del monte: pozos ilegales y robo de agua, sifonar gasóleo, cobre de riego,
tractores, semillas y pesticidas falsos, etiquetas de origen y ecológico falsas, adulterar aceite o leche, matadero
clandestino, tala ilegal, quema de rastrojos y fuego provocado, veneno para fauna, verter a ríos y charcas, peleas de
animales y usura con tierras.

- En la cooperativa del campo aparece «Negocios sucios del campo». Cada delito lleva sus horas, su espera, su riesgo de
  que te pillen, lo que sacas en negro (honrado.hon_negro + contenido.ingreso «bajos_fondos», como en campo_crimen.py) y
  la multa, los puntos de búsqueda y el antecedente que te caen si te trincan (p.delito, p.hon_antecedente).
- Los delitos están en los datos (evolucion.json: crimen_rural) con su formulario en el editor.
- Opción «Delitos sucios del campo» (normal | no); va con la capacidad «delitos» (en línea, con los delitos encendidos).
Subsistema p.sis.crimen_rural; estado en j.crimen_rural (estado_crimen_rural.py).
"""
import random

from . import contenido
from . import trabajos_mundo as TM
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AZAR = random.Random()
GRADOS = ("normal", "no")


def delitos_de(datos):
    return [dict(x) for x in (datos.get("crimen_rural") or [])
            if isinstance(x, dict) and x.get("id") and x.get("nombre") and x.get("hecho")]


@registrar
class CrimenRural(Subsistema):
    nombre = "crimen_rural"

    def grado(self):
        g = self.p.cfg["crimen_rural"]
        return g if g in GRADOS else "normal"

    def si(self):
        return self.grado() != "no" and contenido.permite(self.p, "crimen_rural")

    def st(self):
        return self.p.j.crimen_rural

    def delitos(self):
        return delitos_de(self.p.datos)

    def delito_de(self, ident):
        return next((x for x in self.delitos() if x.get("id") == ident), None)

    def _stat(self, que, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[que] = int(st.stats.get(que, 0) or 0) + int(n)

    def puedo(self, ident):
        """Días que faltan para repetir el delito; 0 si ya se puede."""
        x = self.delito_de(ident)
        if not x or not self.si():
            return 0
        cada = max(1, int(x.get("cada", 1) or 1))
        ultimo = int((self.st().ultima or {}).get(ident, -9999) or -9999)
        return max(0, cada - (int(self.p.dia) - ultimo))

    def _negro(self, n):
        n = int(round(n))
        if n > 0:
            self.p.j.dinero += n
            self.p.hon_negro(n)
            contenido.ingreso(self.p, "bajos_fondos", n)
            self.p.son("dinero", cat="interfaz")
        return n

    def _denuncia(self, puntos, texto, gravedad):
        if puntos > 0:
            self.p.delito(int(puntos), texto, denuncia=True)
        self.p.hon_antecedente(max(1, min(3, int(gravedad or 1))), texto)

    def hacer(self, ident, azar=AZAR):
        """Un delito rural: si sale bien, dinero negro; si te pillan, multa, búsqueda y antecedente."""
        p, x = self.p, self.delito_de(ident)
        if not self.si() or not x:
            return False
        falta = self.puedo(ident)
        if falta > 0:
            p.decir(tr("La comarca está revuelta por lo último: vuelve dentro de {dias} días.").format(dias=falta), True)
            return False
        p.pasar_horas(float(x.get("horas", 0) or 0))
        st = self.st()
        if not isinstance(st.ultima, dict):
            st.ultima = {}
        st.ultima[ident] = int(p.dia)
        self._stat("hechos")
        nombre = str(x["nombre"])
        riesgo = float(x.get("riesgo", 20) or 0)
        if azar.random() * 100.0 < riesgo:
            multa = int(x.get("multa", 0) or 0)
            gravedad = int(x.get("gravedad", 1) or 1)
            if multa:
                p.j.banco -= multa
            self._denuncia(int(x.get("delito", 1) or 1), nombre, gravedad)
            p.cambiar_ciudadania(-2.0 * gravedad)
            p.son("multa", vol=0.6)
            self._stat("pillados")
            p.decir(str(x.get("pillado") or tr("Te pillan y te denuncian.")), True)
            if multa:
                p.decir(tr("Multa de {euros} y antecedentes por {delito}.").format(euros=euros(multa), delito=nombre), True)
            return True
        mn = float(x.get("botin_min", 0) or 0)
        mx = float(x.get("botin_max", mn) or mn)
        n = self._negro(azar.uniform(min(mn, mx), max(mn, mx)))
        self._stat("botin", n)
        p.decir(str(x["hecho"]), True)
        p.decir(tr("Te llevas {euros} en negro.").format(euros=euros(int(n))), True)
        return True

    def opciones_lugar(self, l):
        """En la cooperativa del campo (oficios_jugados.extras)."""
        if not self.si() or l is None or TM.campo_de(l) is None or not self.delitos():
            return []
        return [Opcion(tr("Negocios sucios del campo"), lambda: self._menu(), callado=True,
                        ayuda=tr("Pozos ilegales, gasóleo, cobre, tractores, semillas falsas, aceite adulterado, tala, fuego, veneno, vertidos, peleas y usura. Dinero negro con su riesgo de multa y antecedentes."))]

    def _menu(self):
        app, p = self.p.app, self.p

        def hacer(ident):
            res = self.hacer(ident)
            if m is not None:
                m.refrescar(False)
            return res

        def ops():
            res = []
            for x in self.delitos():
                mn, mx = int(x.get("botin_min", 0) or 0), int(x.get("botin_max", 0) or 0)
                etiqueta = tr("{nombre} · {a}-{b} € en negro · riesgo {r}%").format(
                    nombre=x["nombre"], a=mn, b=mx, r=int(float(x.get("riesgo", 0) or 0)))
                falta = self.puedo(x["id"])
                if falta > 0:
                    etiqueta += tr(" · vuelve en {dias} días").format(dias=falta)
                    res.append(Opcion(etiqueta, lambda: None, ayuda=str(x.get("ayuda", ""))))
                else:
                    res.append(Opcion(etiqueta, lambda ident=x["id"]: hacer(ident), callado=True,
                                      ayuda=str(x.get("ayuda", ""))))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de la cooperativa.")))
            return res

        m = Menu(app, tr("Negocios sucios del campo"), ops)
        app.abrir(m)
        return m


def opciones(lista_p):
    return [lista_p("crimen_rural", tr("Delitos sucios del campo"),
                    {"normal": tr("normal"), "no": tr("no")},
                    tr("Con normal, que es lo de serie, en la cooperativa del campo tienes «Negocios sucios del campo»: pozo ilegal, robo de gasóleo y cobre, tractores, semillas y pesticidas falsos, etiquetas falsas, aceite adulterado, matadero clandestino, tala ilegal, quema de rastrojos, fuego provocado, veneno para fauna, vertidos, peleas de animales y usura. Lo que sacas es dinero negro; si te pillan, multa, búsqueda y antecedentes. Con no, no aparece. En un servidor, con los delitos encendidos."),
                    depende="campo_conflictos")]