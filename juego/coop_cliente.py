"""Salas cooperativas y tablón de encargos entre jugadores, lado del juego (subsistema coop_cliente).

Lo arbitra servidor/coop.py y se abre desde el menú En línea (menus_coop.py). El servidor manda mensajes «coop» con el
estado de las salas y encargos; el método mensaje() los guarda en p.sv["coop"] y avisa cuando llega un pago o un
reparto. Con un servidor anterior que no conozca «coop» el menú queda vacío y no pasa nada.
"""
from .i18n import tr
from .subsistemas import Subsistema, registrar


@registrar
class CoopCliente(Subsistema):
    nombre = "coop_cliente"

    def estado(self):
        """Último estado cooperativo que ha mandado el servidor (vacío si aún no ha llegado nada)."""
        p = self.p
        sv = getattr(p, "sv", None)
        if not isinstance(sv, dict):
            return {"salas": [], "encargos": [], "mi_sala": ""}
        d = sv.get("coop")
        if not isinstance(d, dict):
            d = sv["coop"] = {"salas": [], "encargos": [], "mi_sala": ""}
        return d

    def enviar(self, que, **datos):
        """Manda una acción cooperativa al servidor. Devuelve False si no se está en un servidor."""
        p = self.p
        if not getattr(p, "en_servidor", False) or getattr(p, "red", None) is None:
            return False
        msg = {"t": "coop", "que": que}
        msg.update(datos)
        try:
            p.red.enviar(msg)
        except (OSError, ValueError, AttributeError):
            return False
        return True

    def sala(self):
        """La sala en la que estoy, o None."""
        est = self.estado()
        sid = est.get("mi_sala") or ""
        for s in est.get("salas") or []:
            if isinstance(s, dict) and s.get("id") == sid:
                return s
        return None

    def mi_nombre(self):
        p = self.p
        red = getattr(p, "red", None)
        return str(getattr(red, "nombre", "") or "")

    def mensaje(self, m):
        """Atiende un mensaje «coop» del servidor."""
        p = self.p
        ev = m.get("ev")
        if ev == "estado":
            p.sv["coop"] = {"salas": [s for s in (m.get("salas") or []) if isinstance(s, dict)],
                            "encargos": [e for e in (m.get("encargos") or []) if isinstance(e, dict)],
                            "mi_sala": str(m.get("mi_sala") or "")}
            return
        if ev == "reparto":
            reparto = m.get("reparto") or {}
            if not isinstance(reparto, dict) or not reparto:
                return
            try:
                total = max(0, int(m.get("total", 0) or 0))
            except (TypeError, ValueError):
                total = sum(max(0, int(v or 0)) for v in reparto.values())
            partes = ", ".join("%s: %s" % (str(k), max(0, int(v or 0))) for k, v in reparto.items())
            p.decir(tr("Reparto del botín ({total} euros): {partes}.").format(total=total, partes=partes), True)
            return
        if ev == "pago":
            try:
                n = max(0, int(m.get("n", 0) or 0))
            except (TypeError, ValueError):
                n = 0
            if n <= 0:
                return
            p.j.dinero += n
            try:
                p.j.stats["dinero_ganado"] = p.j.stats.get("dinero_ganado", 0) + n
            except (AttributeError, KeyError, TypeError):
                pass
            p.son("dinero", cat="interfaz")
            p.decir(tr("Cobras {n} euros de un encargo cooperativo. Llevas {dinero}.").format(n=n, dinero=p.j.dinero), True)