"""Las peleas clandestinas y la denuncia (1.8.8): premios auditados, trampas, salud, pistas y recompensa cívica."""
from juego import contenido
from juego import ring_calle
from editor import esquema


class _Azar:
    def __init__(self, valor=0.0):
        self.valor = valor

    def random(self):
        return self.valor

    def uniform(self, a, b):
        return (a + b) / 2.0

    def choice(self, seq):
        return seq[0]


def _partida(robot):
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["patrullas_calle"] = False
    p.cfg["ambulancias"] = False
    p.cfg["charla_peatones"] = "nada"
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    p.lluvia = False
    return p


def test_pelear_ganar_perder_trampas_y_cooldown(robot, monkeypatch):
    p = _partida(robot)
    c = p.sis.ring_calle
    assert c.si()
    p.j.dinero = 1000
    p.j.salud = 100.0
    p.dia = 1
    auditado = []
    monkeypatch.setattr(contenido, "ingreso", lambda jug, fuente, n: auditado.append((jug, fuente, n)))
    t = c.pelear("callejera", azar=_Azar(0.0))
    assert "Ganas la pelea" in t and "60" in t
    assert p.j.dinero == 1000 - 10 + 60
    assert auditado[-1] == (p, "bajos_fondos", 60)
    assert p.j.ring_calle.stats.get("ganadas") == 1
    # El mismo día no deja repetir y no cobra entrada.
    assert "hasta mañana" in c.pelear("callejera", azar=_Azar(0.0)) and p.j.dinero == 1050
    # Al día siguiente, jugar sucio: 25 % más de premio (280 -> 350).
    p.dia = 2
    t = c.pelear("jaula", sucio=True, azar=_Azar(0.0))
    assert "con trampas" in t and "350" in t
    assert p.j.dinero == 1050 - 50 + 350 and auditado[-1] == (p, "bajos_fondos", 350)
    # Perder: 0.99 supera cualquier probabilidad; el daño depende de la dificultad y de jugar sucio.
    p.dia = 3
    p.j.dinero = 1000
    salud = p.j.salud
    t = c.pelear("campeonato", sucio=True, azar=_Azar(0.99))
    assert "Pierdes la pelea" in t
    assert 25 <= salud - p.j.salud <= 45 and p.j.dinero == 1000 - 150
    assert p.j.ring_calle.stats.get("perdidas") == 1
    # Con poca salud no se puede pelear.
    p.dia = 4
    p.j.salud = 10.0
    assert "condiciones" in c.pelear("callejera", azar=_Azar(0.0))
    assert p.j.ring_calle.ultimo == 3


def test_investigar_pistas_denunciar_y_recompensa(robot, monkeypatch):
    p = _partida(robot)
    c = p.sis.ring_calle
    p.dia = 1
    p.j.dinero = 0
    t = c.investigar(azar=_Azar(0.0))
    assert "pista nueva" in t and "1 de 3" in t
    assert "preguntando por el ring hoy" in c.investigar(azar=_Azar(0.0))
    p.dia = 2
    c.investigar(azar=_Azar(0.0))
    p.dia = 3
    t = c.investigar(azar=_Azar(0.0))
    assert "3 de 3" in t and "suficientes" in t
    # Denunciar: cobra la recompensa cívica auditada y sube la reputación.
    auditado = []
    monkeypatch.setattr(contenido, "ingreso", lambda jug, fuente, n: auditado.append((jug, fuente, n)))
    antes = p.j.ciudadania
    t = c.denunciar()
    assert "desmantelan el ring" in t and "250" in t
    assert p.j.dinero == 250 and auditado == [(p, "vida", 250)]
    assert p.j.ciudadania > antes and p.j.ring_calle.pistas == 0
    assert c.denunciar().startswith("Necesitas 3 pistas")


def test_el_editor_los_datos_y_las_opciones():
    assert "ajuste_ring_calle" in esquema.ESQUEMAS and "lucha_ring" in esquema.ESQUEMAS
    assert any(s[0] == "luchas_ring" for s in esquema.SECCIONES)
    assert [x["id"] for x in ring_calle.LUCHAS] == ["callejera", "jaula", "campeonato"]
    assert ring_calle.lucha("jaula")["premio"] == 280
    vistos = {}

    def si_no(k, titulo, ayuda=""):
        vistos[k] = (titulo, ayuda)
        return k
    assert ring_calle.opciones(si_no) == ["ring_calle"] and "ring_calle" in vistos