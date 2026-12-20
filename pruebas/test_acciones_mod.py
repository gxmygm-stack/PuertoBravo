"""Pruebas unitarias de acciones_mod (acciones declarativas de lugar sin código Python)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import acciones_mod
from juego.estado_acciones_mod import EstadoAccionesMod


def _partida(dinero=50):
    mensajes = []
    j = SimpleNamespace(acciones_mod=EstadoAccionesMod(), dinero=dinero, prestigio=0, salud=95)

    def pagar(cant):
        if j.dinero < cant:
            mensajes.append("sin dinero")
            return False
        j.dinero -= cant
        return True

    p = SimpleNamespace(
        j=j, cfg={"acciones_mod": True}, decir=lambda m: mensajes.append(m),
        pagar=pagar, sis=SimpleNamespace(),
    )
    return p, mensajes


def test_acciones_declarativas_condicion_coste_efectos_y_marca():
    acciones_mod.registrar_acciones([
        {
            "id": "abrir_archivo",
            "tipo_lugar": "biblioteca",
            "texto": "Consultar archivo antiguo",
            "ayuda": "Revisa documentos antiguos.",
            "coste_dinero": 20,
            "efectos": {"prestigio": 5, "salud": 10},
            "marca_salida": "archivo_visto",
            "mensaje": "Consultas el archivo.",
        },
        {
            "id": "copiar_plano",
            "tipo_lugar": "biblioteca",
            "texto": "Copiar plano",
            "condicion_marca": "archivo_visto",
            "efectos": {"prestigio": 10},
        },
    ])
    p, mensajes = _partida()
    assert len(acciones_mod.acciones_para_lugar(p, "biblioteca")) == 1
    assert acciones_mod.ejecutar_accion(p, "abrir_archivo") is True
    assert p.j.dinero == 30 and p.j.prestigio == 5 and p.j.salud == 100
    assert len(acciones_mod.acciones_para_lugar(p, "biblioteca")) == 2
    assert acciones_mod.ejecutar_accion(p, "copiar_plano") is True
    assert p.j.prestigio == 15
    assert "Consultas el archivo." in mensajes


def test_texto_de_mod_no_pasa_por_tabla_de_traduccion_y_fallo_de_pago():
    acciones_mod.registrar_acciones([
        {"id": "caro", "texto": "Texto propio del mod", "coste_dinero": 100,
         "efectos": '{"animo": 25}', "ayuda": "Ayuda propia"},
    ])
    p, mensajes = _partida(dinero=10)
    assert acciones_mod.ejecutar_accion(p, "caro") is False
    assert p.j.dinero == 10 and p.j.animo == 0 if hasattr(p.j, "animo") else p.j.dinero == 10
    assert any("sin dinero" in m for m in mensajes)
    sis = acciones_mod.AccionesMod(p)
    assert sis.si() is True and sis.activo() is True
    ops = sis.opciones_lugar(SimpleNamespace(id="l1", tipo="biblioteca"))
    assert len(ops) == 1
    assert ops[0].texto == "Texto propio del mod"
    assert ops[0].ayuda == "Ayuda propia"