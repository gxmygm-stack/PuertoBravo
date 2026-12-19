"""La farmacia clínica y el botiquín: receta, dosis, caducidad, efectos secundarios e interacciones.

- En la farmacia aparece «Botiquín y farmacia clínica»: se compran medicamentos sin receta y, si el médico de
  cabecera te ha recetado uno, también los que necesitan receta (salud.py: st.receta).
- Cada compra guarda unidades y fecha de caducidad (AJ.caduca_dias). Al día siguiente se retiran las caducadas.
- Tomar(id) gasta una dosis, exige que estés enfermo de lo que trata, acorta la enfermedad y anota los efectos
  secundarios (sueño, molestias de estómago...). Mezclar dos medicamentos incompatibles el mismo día dispara una
  interacción: aviso, efecto más largo y un golpe a la salud.
- Opción «Farmacia clínica»: sí o no. En servidor va con la vida diaria (contenido.py).
- Medicamentos, efectos e interacciones en evolucion.json (sección «medicamentos»), con esquema en el editor.
  Subsistema p.sis.farmacia_clinica; estado en j.farmacia_clinica (estado_farmacia_clinica.py).
"""
from . import contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("farmacia_clinica", {
    "caduca_dias": 365,
    "max_dosis": 20,
    "receta_dias": 30,
}, {
    "frases_sin_medicamento": ["No tienes ninguna unidad de {nombre} en el botiquín."],
    "frases_caducada": ["Se han caducado {n} unidades de {nombre}."],
    "frases_compra": ["Compras {n} × {nombre} por {euros}."],
    "frases_receta": ["{nombre} necesita receta: pide cita con el médico de cabecera primero."],
    "frases_no_enfermo": ["Ahora no necesitas {nombre}: no tienes {enfermedad}."],
    "frases_tomar": ["Tomas {nombre}. {efecto}"],
    "frases_interaccion": ["¡Cuidado! Mezclar {otro} con {nombre} sienta mal: el efecto secundario dura más y te marea."],
    "frases_sin_efecto": ["Sin efectos secundarios aparentes."],
    "frases_tope": ["Ya llevas demasiadas dosis de {nombre}: no caben más en el botiquín."],
})

MEDICAMENTOS = []
INTERACCIONES = [("antigripal", "antiviral"), ("antigripal", "antihistaminico"), ("paracetamol", "antiviral"), ("antigripal", "paracetamol")]


def configurar(datos):
    MEDICAMENTOS[:] = [x for x in (datos.get("medicamentos") or []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]


def medicamento(ident):
    return next((x for x in MEDICAMENTOS if x.get("id") == ident), None)


@registrar
class FarmaciaClinica(Subsistema):
    nombre = "farmacia_clinica"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def si(self):
        return bool(self.p.cfg["farmacia_clinica"]) and contenido.permite(self.p, "farmacia_clinica")

    def st(self):
        return self.p.j.farmacia_clinica

    def _stat(self, k, n=1):
        st = self.st()
        if not isinstance(st.stats, dict):
            st.stats = {}
        st.stats[k] = int(st.stats.get(k, 0) or 0) + int(n)

    def _al_dia(self, dia=None, **kw):
        if not self.si():
            return
        st = self.st()
        hoy = int(self.p.dia if dia is None else dia)
        meds = st.medicinas if isinstance(st.medicinas, dict) else {}
        for mid, lote in list(meds.items()):
            if not isinstance(lote, dict):
                meds.pop(mid, None)
                continue
            if hoy > int(lote.get("caduca", 999999) or 0):
                n = int(lote.get("n", 0) or 0)
                meds.pop(mid, None)
                if n > 0:
                    self._stat("caducadas", n)
                    m = medicamento(mid) or {}
                    self.p.decir(AJ.frase("frases_caducada", n=n, nombre=str(m.get("nombre", mid))), True)
        st.medicinas = meds

    def unidades(self, ident):
        lote = (self.st().medicinas or {}).get(ident)
        return int(lote.get("n", 0) or 0) if isinstance(lote, dict) else 0

    def_receta_necesaria = staticmethod(lambda m: bool(m.get("receta")))

    def tiene_receta(self, m):
        if not m.get("receta"):
            return True
        try:
            stv = self.p.sis.salud.st()
            return stv.receta == m.get("enfermedad") and int(self.p.dia) - int(getattr(stv, "receta_dia", self.p.dia) or self.p.dia) <= AJ.entero("receta_dias")
        except (AttributeError, KeyError, TypeError, ValueError):
            return self.p.sis.salud.st().receta == m.get("enfermedad")

    def comprar(self, ident, n=1):
        p = self.p
        if not self.si():
            return 0
        m = medicamento(ident) or (ident if isinstance(ident, dict) else None)
        if not m:
            return 0
        n = max(1, int(n))
        if not self.tiene_receta(m):
            p.decir(AJ.frase("frases_receta", nombre=str(m["nombre"])), True)
            return 0
        tiene = self.unidades(m["id"])
        if tiene + n > AJ.entero("max_dosis"):
            p.decir(AJ.frase("frases_tope", nombre=str(m["nombre"])), True)
            return 0
        coste = int(m.get("precio", 0) or 0) * n
        if coste > 0 and not p.pagar(coste):
            return 0
        st = self.st()
        meds = st.medicinas if isinstance(st.medicinas, dict) else {}
        caduca = int(p.dia) + AJ.entero("caduca_dias")
        meds[m["id"]] = {"n": tiene + n, "caduca": caduca}
        st.medicinas = meds
        self._stat("compradas", n)
        p.decir(AJ.frase("frases_compra", n=n, nombre=str(m["nombre"]), euros=euros(coste)), True)
        return n

    def efecto_de(self, m):
        return str(m.get("efecto", "") or "")

    def efecto_activo(self, ident=None):
        hoy = int(self.p.dia)
        for e in self.st().efectos or []:
            if not isinstance(e, dict) or hoy > int(e.get("hasta", -1) or -1):
                continue
            if ident is None or e.get("id") == ident:
                return e
        return None

    def _interaccion(self, m):
        st = self.st()
        ult = st.ultima if isinstance(st.ultima, dict) else {}
        otro = ult.get("id")
        if not otro or int(ult.get("dia", -1)) != int(self.p.dia) or otro == m["id"]:
            return None
        for a, b in INTERACCIONES:
            if {a, b} == {otro, m["id"]}:
                return medicamento(otro) or {"nombre": otro}
        return None

    def tomar(self, ident):
        p = self.p
        if not self.si():
            return False
        m = medicamento(ident) or ident
        if self.unidades(m["id"]) <= 0:
            p.decir(AJ.frase("frases_sin_medicamento", nombre=str(m["nombre"])), True)
            return False
        try:
            e = p.sis.salud.actual()
        except (AttributeError, KeyError, TypeError, ValueError):
            e = None
        if e is None or e.get("id") != m.get("enfermedad"):
            nombre_enf = str((e or {}).get("nombre", m.get("enfermedad", "")))
            p.decir(AJ.frase("frases_no_enfermo", nombre=str(m["nombre"]), enfermedad=nombre_enf), True)
            return False
        st = self.st()
        lote = st.medicinas[m["id"]]
        lote["n"] = int(lote.get("n", 0) or 0) - 1
        if lote["n"] <= 0:
            st.medicinas.pop(m["id"], None)
        try:
            stv = p.sis.salud.st()
            if stv.enferma and stv.enferma.get("id") == e["id"]:
                stv.enferma["hasta"] = min(int(stv.enferma["hasta"]), int(p.dia) + 1)
        except (AttributeError, KeyError, TypeError, ValueError):
            pass
        efecto = self.efecto_de(m)
        hasta = int(p.dia) + 1
        inter = self._interaccion(m)
        if inter:
            self._stat("interacciones")
            hasta = int(p.dia) + 2
            p.decir(AJ.frase("frases_interaccion", otro=str(inter.get("nombre", "otro")), nombre=str(m["nombre"])), True)
            try:
                p.j.salud = max(10, int(getattr(p.j, "salud", 100)) - 5)
            except (AttributeError, TypeError, ValueError):
                pass
        if efecto:
            if not isinstance(st.efectos, list):
                st.efectos = []
            st.efectos.append({"id": efecto, "hasta": hasta, "de": m["id"]})
        st.ultima = {"id": m["id"], "dia": int(p.dia)}
        self._stat("tomas")
        p.son("tomar_pastillas", cat="interfaz")
        p.decir(AJ.frase("frases_tomar", nombre=str(m["nombre"]), efecto=efecto or AJ.frase("frases_sin_efecto")), True)
        return True

    def estado_txt(self):
        meds = []
        for m in MEDICAMENTOS:
            n = self.unidades(m["id"])
            if n > 0:
                meds.append(f"{m['nombre']} × {n}")
        e = self.efecto_activo()
        extra = f". {tr('Efecto activo: {e}').format(e=e.get('id'))}" if e else ""
        return (", ".join(meds) if meds else AJ.frase("frases_sin_medicamento", nombre=tr("nada"))) + extra

    def opciones_farmacia(self):
        p = self.p
        if not self.si():
            return []
        out = []
        for m in MEDICAMENTOS:
            if not self.tiene_receta(m):
                continue
            out.append(Opcion(lambda m=m: tr("{nombre}: {precio}").format(nombre=m["nombre"], precio=euros(int(m.get("precio", 0) or 0))),
                              lambda mid=m["id"]: self.comprar(mid), ayuda=tr("Para {e}. {ayuda}").format(e=m.get("enfermedad", ""), ayuda=m.get("ayuda", ""))))
        return out

    def menu(self):
        p, app = self.p, self.p.app
        m = None

        def ops():
            res = [Opcion(self.estado_txt(), lambda: None, ayuda=tr("Lo que llevas en el botiquín y los efectos activos."))]
            for med in MEDICAMENTOS:
                n = self.unidades(med["id"])
                if n <= 0:
                    continue
                res.append(Opcion(lambda med=med, n=n: tr("Tomar {nombre} (tienes {n})").format(nombre=med["nombre"], n=n),
                                  lambda mid=med["id"]: self.tomar(mid), callado=True,
                                  ayuda=tr("Para {e}. Efecto secundario: {ef}").format(e=med.get("enfermedad", ""), ef=med.get("efecto") or tr("ninguno"))))
            res.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
            return res
        m = Menu(app, tr("Tu botiquín y la farmacia clínica"), ops)
        app.abrir(m)
        return m

    def opciones_lugar(self, l):
        if not self.si() or l is None or getattr(l, "tipo", "") != "farmacia":
            return []
        return [Opcion(tr("Botiquín y farmacia clínica"), self.menu,
                       ayuda=tr("Compra medicamentos con o sin receta, mira la caducidad y toma dosis controlando efectos e interacciones."))]


def opciones(si_no):
    return [si_no("farmacia_clinica", tr("La farmacia clínica y el botiquín"),
                  tr("Con sí, que es lo de serie, en la farmacia puedes comprar medicamentos sin receta y los recetados por el médico, con caducidad, dosis, efectos secundarios e interacciones. Con no, solo queda la farmacia normal."))]
