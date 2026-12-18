"""Ampliación del huerto: bancales extra, maquinaria y jornalero (1.8.8)."""
from juego import mundo as M, huerto as H
from editor import esquema
from pruebas.test_193_huerto import _partida


def test_bancales_extra_se_compran_y_caben(robot):
    p = _partida(robot)
    h = p.sis.huerto
    p.j.dinero = 100000
    assert len(h._camas()) == 1
    assert "Compras un bancal" in h.comprar_bancal()
    assert len(h._camas()) == 2
    assert "un bancal" in h.comprar_bancal()
    assert len(h._camas()) == 3
    assert "No cabe otro bancal" in h.comprar_bancal()
    assert len(h._camas()) == 3
    assert "3 bancales" in h.estado_txt()


def test_maquinaria_ahorra_agua_y_horas(robot):
    p = _partida(robot)
    h = p.sis.huerto
    p.j.dinero = 100000
    h.st().invernadero = True
    h.sembrar("lechuga")
    cama = h._camas()[0]
    cama["agua"] = 100.0
    p.lluvia = False
    h._al_dia(p.dia + 1)
    base = 100.0 - cama["agua"]
    assert base == H.AJ("huerto_agua_invernadero")
    cama["agua"] = 100.0
    assert "Instalas la mejora 1" in h.comprar_maquinaria()
    assert h.st().maquinaria == 1
    h._al_dia(p.dia + 1)
    assert 0.0 < 100.0 - cama["agua"] < base
    assert h._horas_cosecha() < H.AJ("huerto_cosechar_horas")
    p.j.dinero = 100000
    assert "mejora 2" in h.comprar_maquinaria()
    assert "mejora 3" in h.comprar_maquinaria()
    assert "al máximo" in h.comprar_maquinaria()
    assert h.st().maquinaria == H.AJ.entero("huerto_maquinaria_max")


def test_jornalero_riega_cobra_y_se_va_sin_cobrar(robot):
    p = _partida(robot)
    h = p.sis.huerto
    p.j.dinero = 1000
    p.lluvia = False
    h.sembrar("lechuga")
    cama = h._camas()[0]
    cama["agua"] = 20.0
    assert "Contratas un jornalero" in h.jornalero()
    assert h.st().jornalero
    antes = p.j.dinero
    h._al_dia(p.dia + 1)
    assert p.j.dinero == antes - H.AJ.entero("huerto_jornal_dia")
    assert cama["agua"] > 50.0
    assert "jornalero" in h.estado_txt()
    assert "Despides al jornalero" in h.jornalero()
    assert not h.st().jornalero
    p.j.dinero = 1000
    h.jornalero()
    p.j.dinero = 0
    h._al_dia(p.dia + 1)
    assert not h.st().jornalero


def test_datos_editor_y_guardado(robot):
    d = M.cargar_datos(con_mods=False, traducir=False)
    serie = d["huerto"][0]
    assert set(H.AJ._n) | set(H.AJ._l) <= set(serie)
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_huerto"]["campos"]}
    assert set(H.AJ._n) | set(H.AJ._l) <= campos
    p = _partida(robot)
    h = p.sis.huerto
    p.j.dinero = 100000
    h.comprar_bancal()
    h.comprar_maquinaria()
    h.jornalero()
    j2 = type(p.j)()
    j2.de_dict(p.j.a_dict())
    assert j2.huerto.bancales == 1 and j2.huerto.maquinaria == 1 and j2.huerto.jornalero