"""Instancias cooperativas compartidas (2-4 jugadores) y tablón de encargos entre jugadores.

Módulo independiente de servidor/nucleo.py para facilitar la integración progresiva sin riesgos:
- Gestiona salas cooperativas privadas con líder, miembros, límite de capacidad, estado de «listo»,
  estado compartido sincronizable y reparto equitativo del botín.
- Incluye un tablón básico de encargos entre jugadores (publicar, aceptar, completar).
"""


class GestorSalasCoop:
    def __init__(self, max_por_sala=4):
        self.max_por_sala = max(2, int(max_por_sala))
        self.salas = {}
        self.encargos = {}
        self._seq_sala = 0
        self._seq_encargo = 0

    def crear_sala(self, lider, actividad="general", max_jugadores=None):
        """Crea una sala cooperativa privada y devuelve su identificador."""
        if not str(lider or "").strip():
            return ""
        self._seq_sala += 1
        sid = f"coop-{self._seq_sala:04d}"
        cap = max(2, min(self.max_por_sala, int(max_jugadores or self.max_por_sala)))
        self.salas[sid] = {
            "id": sid,
            "lider": str(lider),
            "actividad": str(actividad),
            "max": cap,
            "miembros": {str(lider): False},  # jugador -> listo
            "estado": {},
            "activa": True,
        }
        return sid

    def unirse(self, sid, jugador):
        """Añade un jugador si hay sitio y la sala sigue abierta."""
        s = self.salas.get(sid)
        if not s or not s["activa"]:
            return False
        j = str(jugador)
        if j in s["miembros"]:
            return True
        if len(s["miembros"]) >= s["max"]:
            return False
        s["miembros"][j] = False
        return True

    def salir(self, sid, jugador):
        """Saca a un jugador; si queda vacía cierra la sala."""
        s = self.salas.get(sid)
        if not s:
            return False
        j = str(jugador)
        s["miembros"].pop(j, None)
        if not s["miembros"]:
            s["activa"] = False
        elif s["lider"] == j:
            s["lider"] = next(iter(s["miembros"]))
        return True

    def marcar_listo(self, sid, jugador, listo=True):
        """Actualiza el estado de preparación de un miembro."""
        s = self.salas.get(sid)
        j = str(jugador)
        if not s or j not in s["miembros"]:
            return False
        s["miembros"][j] = bool(listo)
        return True

    def todos_listos(self, sid):
        """Devuelve True si hay al menos 2 miembros y todos están listos."""
        s = self.salas.get(sid)
        return bool(s and len(s["miembros"]) >= 2 and all(s["miembros"].values()))

    def actualizar_estado(self, sid, clave, valor):
        """Sincroniza una clave arbitraria del estado compartido de la instancia."""
        s = self.salas.get(sid)
        if not s or not s["activa"]:
            return False
        s["estado"][str(clave)] = valor
        return True

    def repartir_botin(self, sid, total):
        """Divide un importe total entre los miembros presentes."""
        s = self.salas.get(sid)
        if not s or not s["miembros"]:
            return {}
        miembros = list(s["miembros"].keys())
        n = len(miembros)
        base = max(0, int(total)) // n
        resto = max(0, int(total)) - base * n
        reparto = {m: base for m in miembros}
        reparto[miembros[0]] += resto
        return reparto

    def publicar_encargo(self, autor, descripcion, recompensa):
        """Publica un encargo entre jugadores."""
        self._seq_encargo += 1
        eid = f"enc-{self._seq_encargo:04d}"
        self.encargos[eid] = {
            "id": eid,
            "autor": str(autor),
            "descripcion": str(descripcion),
            "recompensa": max(0, int(recompensa)),
            "aceptado_por": "",
            "completado": False,
        }
        return eid

    def aceptar_encargo(self, eid, jugador):
        """Un jugador distinto al autor acepta el encargo."""
        e = self.encargos.get(eid)
        if not e or e["completado"] or e["aceptado_por"] or e["autor"] == str(jugador):
            return False
        e["aceptado_por"] = str(jugador)
        return True

    def completar_encargo(self, eid, jugador):
        """Completa un encargo aceptado y devuelve la recompensa."""
        e = self.encargos.get(eid)
        if not e or e["completado"] or e["aceptado_por"] != str(jugador):
            return 0
        e["completado"] = True
        return e["recompensa"]

    def listar_encargos_abiertos(self):
        """Devuelve la lista de encargos disponibles para aceptar."""
        return [dict(e) for e in self.encargos.values() if not e["completado"] and not e["aceptado_por"]]
