"""Pruebas unitarias de acciones_mod (acciones declarativas de lugar sin código Python)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import acciones_mod
from juego.estado_acciones_mod import EstadoAccionesMod


def test_acciones_declarativas_condicion_coste_efectos_y_marca():
    acciones_mod.registrar_acciones([
        {
            "id": "abrir_archivo",
            "tipo_lugar": "biblioteca",
            "texto": "Consultar archivo antiguo",
            "coste_dinero": 20,
            "efectos": {"prestigio": 5},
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
    j = SimpleNamespace(acciones_mod=EstadoAccionesMod(), dinero=50, prestigio=0)
    p = SimpleNamespace(j=j, cfg=SimpleNamespace(acciones_mod=True), decir=lambda m: None)

    assert len(acciones_mod.acciones_para_lugar(p, "biblioteca")) == 1
    assert acciones_mod.ejecutar_accion(p, "abrir_archivo") is True
    assert j.dinero == 30 and j.prestigio == 5
    assert len(acciones_mod.acciones_para_lugar(p, "biblioteca")) == 2
    assert acciones_mod.ejecutar_accion(p, "copiar_plano") is True
    assert j.prestigio == 15
