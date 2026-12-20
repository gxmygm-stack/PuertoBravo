"""Salas cooperativas y tablón de encargos entre jugadores (servidor).

Mixin de Servidor: lo que el juego llama «cooperativo» en el menú En línea. Las salas y encargos viven en
salas_coop.py, que no depende del servidor, y aquí se atienden los mensajes «coop», se cobra el depósito de los encargos
y se paga la recompensa al completarlos. El estado se guarda en el almacén del servidor para que no se pierda al parar.
"""
from .economia import si
from .idioma import es
from .salas_coop import GestorSalasCoop, MAX_ENCARGOS_ABIERTOS
import time

MAX_RECOMPENSA_COOP = 50000


class Coop:
    """Mixin de Servidor."""

    def coop_iniciar(self):
        self.salas_coop = GestorSalasCoop(max_por_sala=4)
        try:
            self.salas_coop.cargar(self.alm.meta("salas_coop", {}))
        except (TypeError, ValueError):
            pass

    def _coop_guardar(self):
        try:
            self.alm.poner_meta("salas_coop", self.salas_coop.a_dicc())
        except (TypeError, ValueError):
            pass

    def _coop_estado_para(self, j):
        g = self.salas_coop
        sid = g.sala_de(j.nombre)
        salas = g.salas_abiertas()
        if sid and all(s["id"] != sid for s in salas):
            propia = g.sala_publica(sid)
            if propia:
                salas.append(propia)
        return {"t": "coop", "ev": "estado", "salas": salas, "encargos": g.listar_encargos(), "mi_sala": sid}

    def _coop_mandar(self, j):
        if j is not None and j.dentro and not j.bot:
            self._enviar(j, self._coop_estado_para(j))

    def _coop_mandar_a(self, nombre, msg):
        for o in list(self.jugadores.values()):
            if o.dentro and o.nombre == nombre:
                self._enviar(o, msg)

    def _coop_broadcast(self):
        for o in list(self.jugadores.values()):
            self._coop_mandar(o)

    def _coop_error(self, j, texto):
        self._aviso(j, es(texto), "error")

    def _coop_pagar(self, j, n, texto):
        """Paga una recompensa ya depositada: su juego lo apunta como dinero reconocido por el servidor."""
        j.dinero += n
        if j.saldo is not None:
            j.saldo += n
        if si(self.cfg["economia"]) and not j.bot and j.cuenta is not None:
            j.fiado.append([time.monotonic(), n])
            self._guardar_saldo(j)
        self._enviar(j, {"t": "coop", "ev": "pago", "n": n, "texto": es(str(texto))})

    def _m_coop(self, j, m):
        g = self.salas_coop
        que = str(m.get("que") or "")
        if que in ("estado", "tablero", "pedir"):
            return self._coop_mandar(j)
        if not self.por_minuto(j, "coop"):
            return self._coop_error(j, "Vas demasiado deprisa con lo cooperativo. Espera un momento.")
        if que == "crear":
            if g.sala_de(j.nombre):
                return self._coop_error(j, "Ya estás en una sala cooperativa. Sal de ella antes de crear otra.")
            sid = g.crear_sala(j.nombre, m.get("actividad") or "general", m.get("max"))
            if not sid:
                return self._coop_error(j, "No se pudo crear la sala.")
            self._coop_guardar()
            self._coop_broadcast()
            return self._aviso(j, es("Sala cooperativa creada: %s.") % sid, "notificacion")
        if que == "unir":
            sid = str(m.get("sala") or "")
            if g.sala_de(j.nombre) and g.sala_de(j.nombre) != sid:
                return self._coop_error(j, "Ya estás en otra sala cooperativa. Sal de ella antes de unirte a esta.")
            if not g.unirse(sid, j.nombre):
                return self._coop_error(j, "Esa sala ya no existe, está cerrada o está llena.")
            self._coop_guardar()
            self._coop_broadcast()
            return
        if que == "salir":
            sid = g.sala_de(j.nombre)
            if not sid or not g.salir(sid, j.nombre):
                return self._coop_error(j, "No estás en ninguna sala cooperativa.")
            self._coop_guardar()
            self._coop_broadcast()
            return
        if que == "listo":
            sid = g.sala_de(j.nombre)
            listo = m.get("listo", True) not in (False, 0, "0", "no", "false")
            if not sid or not g.marcar_listo(sid, j.nombre, listo):
                return self._coop_error(j, "No estás en ninguna sala cooperativa.")
            self._coop_guardar()
            return self._coop_broadcast()
        if que == "mover":
            sid = g.sala_de(j.nombre)
            if not sid or not g.actualizar_estado(sid, m.get("clave"), m.get("valor")):
                return self._coop_error(j, "No estás en ninguna sala cooperativa o el estado no es válido.")
            self._coop_guardar()
            return self._coop_broadcast()
        if que == "repartir":
            sid = g.sala_de(j.nombre)
            if not sid:
                return self._coop_error(j, "No estás en ninguna sala cooperativa.")
            reparto = g.repartir_botin(sid, m.get("total"))
            if not reparto:
                return self._coop_error(j, "No hay a quién repartir el botín.")
            total = sum(int(v) for v in reparto.values())
            msg = {"t": "coop", "ev": "reparto", "reparto": reparto, "total": max(0, total)}
            for nombre in reparto:
                self._coop_mandar_a(nombre, msg)
            return
        if que == "publicar":
            texto = str(m.get("descripcion") or "").strip()
            try:
                paga = int(m.get("recompensa", 0))
            except (TypeError, ValueError):
                paga = 0
            if not texto:
                return self._coop_error(j, "Escribe qué hay que hacer en el encargo.")
            if paga < 1 or paga > MAX_RECOMPENSA_COOP:
                return self._coop_error(j, "La recompensa tiene que estar entre 1 y %d euros." % MAX_RECOMPENSA_COOP)
            if sum(1 for e in g.encargos.values() if not e["completado"]) >= MAX_ENCARGOS_ABIERTOS:
                return self._coop_error(j, "El tablón está lleno de encargos abiertos. Espera a que se completen algunos.")
            if not self._cobrar(j, paga, es("publicar un encargo cooperativo")):
                return
            eid = g.publicar_encargo(j.nombre, texto, paga)
            if not eid:                                    # no debería pasar después de validar; se devuelve el depósito
                self._coop_pagar(j, paga, "Devolución del depósito del encargo cooperativo.")
                return
            self._coop_guardar()
            self._coop_broadcast()
            return self._aviso(j, es("Encargo publicado: %s.") % eid, "notificacion")
        if que == "aceptar":
            eid = str(m.get("encargo") or "")
            if not g.aceptar_encargo(eid, j.nombre):
                return self._coop_error(j, "Ese encargo ya no está libre o es tuyo.")
            self._coop_guardar()
            return self._coop_broadcast()
        if que == "completar":
            eid = str(m.get("encargo") or "")
            e = g.encargos.get(eid)
            if not e or e["completado"] or e["aceptado_por"] != j.nombre:
                return self._coop_error(j, "Ese encargo no es tuyo o ya está completado.")
            paga = g.completar_encargo(eid, j.nombre)
            if paga <= 0:
                return self._coop_error(j, "Ese encargo ya no está disponible.")
            self._coop_pagar(j, paga, "Has completado un encargo cooperativo de %s." % e["autor"])
            self._coop_guardar()
            self._coop_broadcast()
            return
        return self._coop_error(j, "Esa acción cooperativa no existe en esta versión del servidor.")

    def coop_sale(self, j):
        """Al desconectarse un jugador: lo saca de sus salas y avisa a quien siga dentro."""
        tocadas = self.salas_coop.salir_de_todo(j.nombre)
        if tocadas:
            self._coop_guardar()
            self._coop_broadcast()