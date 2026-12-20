"""Instancias cooperativas compartidas (2-4 jugadores) y tablón de encargos entre jugadores.

Lo arbitra el servidor (servidor/coop.py) y lo usa el juego desde el menú En línea (juego/coop_red.py):
- Salas privadas con líder, miembros, límite de capacidad, estado de «listo», estado compartido y reparto del botín.
- Tablón de encargos entre jugadores: el autor pone la recompensa en depósito, otro la acepta y la cobra al completarla.
"""

MAX_MIEMBROS = 4
MAX_DESCRIPCION = 160
MAX_CLAVE_ESTADO = 40
MAX_VALOR_ESTADO = 200
MAX_ENCARGOS_ABIERTOS = 50


def _texto(valor, tope):
    return str(valor if valor is not None else "").strip()[:tope]


def _entero(valor, por_defecto=0):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


class GestorSalasCoop:
    def __init__(self, max_por_sala=MAX_MIEMBROS):
        self.max_por_sala = max(2, min(MAX_MIEMBROS, _entero(max_por_sala, MAX_MIEMBROS)))
        self.salas = {}
        self.encargos = {}
        self._seq_sala = 0
        self._seq_encargo = 0

    # ---------------------------------------------------------------- salas
    def crear_sala(self, lider, actividad="general", max_jugadores=None):
        """Crea una sala cooperativa privada y devuelve su identificador."""
        lider = _texto(lider, 40)
        if not lider:
            return ""
        self._seq_sala += 1
        sid = f"coop-{self._seq_sala:04d}"
        tope = self.max_por_sala if max_jugadores is None else _entero(max_jugadores, self.max_por_sala)
        cap = max(2, min(self.max_por_sala, tope))
        self.salas[sid] = {
            "id": sid,
            "lider": lider,
            "actividad": _texto(actividad, 30) or "general",
            "max": cap,
            "miembros": {lider: False},  # jugador -> listo
            "estado": {},
            "activa": True,
        }
        return sid

    def unirse(self, sid, jugador):
        """Añade un jugador si hay sitio y la sala sigue abierta."""
        s = self.salas.get(sid)
        j = _texto(jugador, 40)
        if not s or not s["activa"] or not j:
            return False
        if j in s["miembros"]:
            return True
        if len(s["miembros"]) >= s["max"]:
            return False
        s["miembros"][j] = False
        return True

    def salir(self, sid, jugador):
        """Saca a un jugador; si queda vacía cierra la sala y pasa el mando al siguiente."""
        s = self.salas.get(sid)
        if not s or not s["activa"]:
            return False
        j = _texto(jugador, 40)
        if j not in s["miembros"]:
            return False
        s["miembros"].pop(j, None)
        if not s["miembros"]:
            s["activa"] = False
        elif s["lider"] == j:
            s["lider"] = next(iter(s["miembros"]))
        return True

    def sala_de(self, jugador):
        """Identificador de la sala activa en la que está el jugador, o cadena vacía."""
        j = _texto(jugador, 40)
        for sid, s in self.salas.items():
            if s["activa"] and j in s["miembros"]:
                return sid
        return ""

    def salir_de_todo(self, jugador):
        """Saca al jugador de todas las salas activas (al desconectarse) y devuelve los identificadores tocados."""
        tocadas = []
        for sid in list(self.salas):
            s = self.salas[sid]
            if s["activa"] and _texto(jugador, 40) in s["miembros"] and self.salir(sid, jugador):
                tocadas.append(sid)
        return tocadas

    def salas_abiertas(self):
        """Salas activas con sitio para alguien más."""
        return [self.sala_publica(sid) for sid, s in self.salas.items() if s["activa"] and len(s["miembros"]) < s["max"]]

    def sala_publica(self, sid):
        """Copia plana de la sala para mandarla por la red (sin referencias internas)."""
        s = self.salas.get(sid)
        if not s:
            return None
        return {"id": s["id"], "lider": s["lider"], "actividad": s["actividad"], "max": s["max"],
                "miembros": [{"nombre": n, "listo": bool(v)} for n, v in s["miembros"].items()],
                "estado": dict(s["estado"]), "activa": bool(s["activa"])}

    def marcar_listo(self, sid, jugador, listo=True):
        """Actualiza el estado de preparación de un miembro."""
        s = self.salas.get(sid)
        j = _texto(jugador, 40)
        if not s or not s["activa"] or j not in s["miembros"]:
            return False
        s["miembros"][j] = bool(listo)
        return True

    def todos_listos(self, sid):
        """Devuelve True si hay al menos 2 miembros y todos están listos."""
        s = self.salas.get(sid)
        return bool(s and s["activa"] and len(s["miembros"]) >= 2 and all(s["miembros"].values()))

    def actualizar_estado(self, sid, clave, valor):
        """Sincroniza una clave del estado compartido de la instancia (texto corto o número)."""
        s = self.salas.get(sid)
        if not s or not s["activa"]:
            return False
        clave = _texto(clave, MAX_CLAVE_ESTADO)
        if not clave:
            return False
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            valor = _texto(valor, MAX_VALOR_ESTADO)
        s["estado"][clave] = valor
        return True

    def repartir_botin(self, sid, total):
        """Divide un importe total entre los miembros presentes; el resto cae en el primero."""
        s = self.salas.get(sid)
        if not s or not s["activa"] or not s["miembros"]:
            return {}
        miembros = list(s["miembros"].keys())
        n = len(miembros)
        entero = max(0, _entero(total, 0))
        base = entero // n
        reparto = {m: base for m in miembros}
        reparto[miembros[0]] += entero - base * n
        return reparto

    # -------------------------------------------------------------- encargos
    def publicar_encargo(self, autor, descripcion, recompensa):
        """Publica un encargo entre jugadores. La recompensa se deposita aparte, en el servidor."""
        autor = _texto(autor, 40)
        descripcion = _texto(descripcion, MAX_DESCRIPCION)
        paga = max(0, _entero(recompensa, 0))
        if not autor or not descripcion or paga <= 0:
            return ""
        abiertos = sum(1 for e in self.encargos.values() if not e["completado"])
        if abiertos >= MAX_ENCARGOS_ABIERTOS:
            return ""
        self._seq_encargo += 1
        eid = f"enc-{self._seq_encargo:04d}"
        self.encargos[eid] = {
            "id": eid,
            "autor": autor,
            "descripcion": descripcion,
            "recompensa": paga,
            "aceptado_por": "",
            "completado": False,
        }
        cerrados = [k for k, v in self.encargos.items() if v["completado"]]
        for k in cerrados[:-100]:
            self.encargos.pop(k, None)
        return eid

    def aceptar_encargo(self, eid, jugador):
        """Un jugador distinto al autor acepta el encargo."""
        e = self.encargos.get(eid)
        j = _texto(jugador, 40)
        if not e or e["completado"] or e["aceptado_por"] or not j or e["autor"] == j:
            return False
        e["aceptado_por"] = j
        return True

    def completar_encargo(self, eid, jugador):
        """Completa un encargo aceptado y devuelve la recompensa (una sola vez)."""
        e = self.encargos.get(eid)
        if not e or e["completado"] or e["aceptado_por"] != _texto(jugador, 40):
            return 0
        e["completado"] = True
        return e["recompensa"]

    def listar_encargos_abiertos(self):
        """Devuelve la lista de encargos disponibles para aceptar."""
        return [dict(e) for e in self.encargos.values() if not e["completado"] and not e["aceptado_por"]]

    def listar_encargos(self):
        """Todos los encargos en curso o ya cerrados, para el tablón."""
        return [dict(e) for e in self.encargos.values()]

    # ------------------------------------------------------------ persistencia
    def a_dicc(self):
        """Estado serializable para guardarlo en el almacén del servidor."""
        return {"max_por_sala": self.max_por_sala, "seq_sala": self._seq_sala, "seq_encargo": self._seq_encargo,
                "salas": self.salas, "encargos": self.encargos}

    def cargar(self, datos):
        """Carga el estado guardado; ignora lo que no tenga la forma esperada."""
        if not isinstance(datos, dict):
            return False
        salas = datos.get("salas")
        encargos = datos.get("encargos")
        if not isinstance(salas, dict) or not isinstance(encargos, dict):
            return False
        nuevas = {}
        for sid, s in salas.items():
            if not isinstance(s, dict) or not isinstance(s.get("miembros"), dict):
                continue
            miembros = {str(n): bool(v) for n, v in s["miembros"].items() if str(n).strip()}
            if not miembros:
                continue
            maximo = max(2, min(self.max_por_sala, _entero(s.get("max"), self.max_por_sala)))
            lider = str(s.get("lider") or "") if str(s.get("lider") or "") in miembros else next(iter(miembros))
            estado = ({str(k)[:MAX_CLAVE_ESTADO]: (v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)[:MAX_VALOR_ESTADO])
                       for k, v in s["estado"].items()} if isinstance(s.get("estado"), dict) else {})
            nuevas[str(sid)] = {"id": str(sid), "lider": lider, "actividad": _texto(s.get("actividad"), 30) or "general",
                                "max": maximo, "miembros": miembros, "estado": estado, "activa": bool(s.get("activa", True))}
        nuevos_enc = {}
        for eid, e in encargos.items():
            if not isinstance(e, dict):
                continue
            autor = _texto(e.get("autor"), 40)
            paga = max(0, _entero(e.get("recompensa"), 0))
            if not autor or paga <= 0:
                continue
            nuevos_enc[str(eid)] = {"id": str(eid), "autor": autor, "descripcion": _texto(e.get("descripcion"), MAX_DESCRIPCION),
                                    "recompensa": paga, "aceptado_por": _texto(e.get("aceptado_por"), 40),
                                    "completado": bool(e.get("completado"))}
        self.salas = nuevas
        self.encargos = nuevos_enc
        self._seq_sala = max(_entero(datos.get("seq_sala"), 0), len(nuevas),
                             max((_entero(sid.rsplit("-", 1)[-1], 0) for sid in nuevas), default=0))
        self._seq_encargo = max(_entero(datos.get("seq_encargo"), 0), len(nuevos_enc),
                                max((_entero(eid.rsplit("-", 1)[-1], 0) for eid in nuevos_enc), default=0))
        return True