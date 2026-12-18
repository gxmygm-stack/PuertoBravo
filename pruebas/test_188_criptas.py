"""Las catacumbas y los hallazgos (1.8.8): incursión diaria, derrumbe, venta auditada y donación al museo."""
from juego import criptas
from juego import contenido
from editor import esquema


class _Azar:
    def __init__(self, valores):
        self.valores = list(valores)

    def random(self):
        return self.valores.pop(0)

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


def test_explorar_hallazgo_cooldown_y_derrumbe(robot):
    p = _partida(robot)
    c = p.sis.criptas
    assert c.si()
    p.j.dinero = 1000
    p.dia = 10
    # 0.99 > riesgo 18 %; 0.10 < hallazgo 55 %: pieza de 100 euros (media de 40..160).
    t = c.explorar("capilla_vieja", azar=_Azar([0.99, 0.10]))
    assert "encuentras una moneda de plata" in t and "100" in t
    assert p.j.dinero == 1000 - 25
    assert p.j.criptas.piezas == [{"nombre": "una moneda de plata", "valor": 100, "sitio": "capilla_vieja"}]
    assert p.j.criptas.stats["incursiones"] == 1 and p.j.criptas.stats["hallazgos"] == 1
    # El mismo día no deja volver a bajar y no cobra.
    assert "mañana" in c.explorar("capilla_vieja", azar=_Azar([0.99, 0.10]))
    assert p.j.dinero == 1000 - 25
    # Al día siguiente, derrumbe (0.01 < 18 %): pierde salud y no encuentra nada.
    p.dia = 11
    salud = p.j.salud
    t = c.explorar("capilla_vieja", azar=_Azar([0.01, 0.5]))
    assert "derrumbe" in t or "techo" in t
    assert p.j.salud < salud and len(p.j.criptas.piezas) == 1 and p.j.dinero == 1000 - 50
    # Sin dinero no entra.
    p.dia = 12
    p.j.dinero = 0
    assert "bastante dinero" in c.explorar("capilla_vieja", azar=_Azar([0.99, 0.10]))
    assert p.j.criptas.ultimo == 11


def test_vender_audita_y_donar_sube_reputacion(robot, monkeypatch):
    p = _partida(robot)
    c = p.sis.criptas
    p.j.criptas.piezas = [{"nombre": "una moneda de plata", "valor": 100, "sitio": "capilla_vieja"},
                          {"nombre": "un broche de azabache", "valor": 200, "sitio": "panteon_noble"}]
    auditado = []
    monkeypatch.setattr(contenido, "ingreso", lambda jug, fuente, n: auditado.append((jug, fuente, n)))
    dinero = p.j.dinero
    t = c.vender()
    assert "Vendes 2 piezas" in t and "300" in t
    assert p.j.dinero == dinero + 300 and p.j.criptas.piezas == []
    assert auditado == [(p, "bajos_fondos", 300)]
    assert "No llevas piezas" in c.vender()
    # Donar: no da dinero, sube la reputación ciudadana.
    p.j.criptas.piezas = [{"nombre": "un cáliz de estaño", "valor": 180, "sitio": "catacumbas"}]
    antes = p.j.ciudadania
    t = c.donar()
    assert "Entregas 1 piezas" in t and p.j.criptas.piezas == [] and p.j.ciudadania > antes
    assert p.j.criptas.stats.get("donadas") == 1 and p.j.criptas.stats.get("vendidas") == 2


def test_el_editor_los_datos_y_el_menu_del_cementerio(robot):
    assert "ajuste_criptas" in esquema.ESQUEMAS and "sitio_cripta" in esquema.ESQUEMAS
    assert any(s[0] == "sitios_cripta" for s in esquema.SECCIONES)
    assert [s["id"] for s in criptas.SITIOS] == ["capilla_vieja", "panteon_noble", "catacumbas"]
    assert all(s.get("piezas") for s in criptas.SITIOS)
    vistos = {}

    def si_no(k, titulo, ayuda=""):
        vistos[k] = (titulo, ayuda)
        return k
    assert criptas.opciones(si_no) == ["criptas"] and "criptas" in vistos
    p = _partida(robot)
    ops = p.sis.criptas.opciones_lugar()
    assert len(ops) == 1 and ops[0] is not None
    movil = p.sis.criptas.opciones_movil(lambda *a, **k: (a, k))
    assert len(movil) == 1


def test_sin_permiso_de_delitos_no_aparece(monkeypatch):
    class _P:
        cfg = {"criptas": True}
    monkeypatch.setattr(criptas.contenido, "permite", lambda p, s: False)
    c = criptas.Criptas(_P())
    assert not c.si() and c.explorar("capilla_vieja") == "" and c.opciones_lugar() == []