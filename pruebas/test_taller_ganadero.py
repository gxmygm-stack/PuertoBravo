"""Taller ganadero: curtir despojos, recoger plumas, tejer lana y vender; más especies de corral."""
from juego import taller_ganadero as T, ganaderia as G
from ayudas import partida


def _p(robot):
    p = partida(robot, dinero=3000)
    p.lluvia = False
    p.j.mundo_vida.granja = True
    g = p.j.ganaderia
    g.rebano = {"vaca": {"adultos": 1, "crias": [], "gestantes": [], "salud": 100, "hambre": 0, "enfermo": 0},
                "oveja": {"adultos": 2, "crias": [], "gestantes": [], "salud": 100, "hambre": 0, "enfermo": 0},
                "gallina": {"adultos": 6, "crias": [], "gestantes": [], "salud": 100, "hambre": 0, "enfermo": 0},
                "pato": {"adultos": 4, "crias": [], "gestantes": [], "salud": 100, "hambre": 0, "enfermo": 0}}
    g.productos = {"oveja": 8.0}
    g.despojos = {"vaca": 20.0}
    return p


def test_especies_nuevas_y_editor():
    ids = {sp["id"] for sp in G.ESPECIES}
    assert {"pato", "ganso", "pavo", "codorniz", "conejo"} <= ids
    from editor import esquema
    assert any(x[0] == "taller_ganadero" for x in esquema.SECCIONES)


def test_curtir_plumas_tejer_y_vender(robot):
    p = _p(robot)
    t = p.sis.taller_ganadero
    assert t.activa()
    assert "Curtes" in t.curtir() and p.j.ganaderia.despojos["vaca"] == 12.0
    assert t.st().cueros == 1
    assert "Recoges" in t.recoger_plumas() and t.st().plumas >= 1
    assert "Hoy ya" in t.recoger_plumas()
    assert "Tejes" in t.tejer() and p.j.ganaderia.productos["oveja"] == 4.0 and t.st().tejidos == 1
    dinero = p.j.dinero
    importe = int(round(t.valor()))
    assert "Vendes" in t.vender() and p.j.dinero == dinero + importe
    assert t.st().cueros == 0 and t.st().tejidos == 0
    assert "nada" in t.vender()
    p.cfg["taller_ganadero"] = False
    assert not t.activa() and t.opciones_granja(lambda *a, **k: None) == []
