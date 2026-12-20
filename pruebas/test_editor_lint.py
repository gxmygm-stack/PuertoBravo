"""Pruebas unitarias de editor/lint_mods.py (integridad cruzada y serialización de ida y vuelta)."""
import os

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from editor import lint_mods


def test_detecta_duplicados_ciclos_y_salas_rotas():
    datos = {
        "misiones": [
            {"id": "m1", "depende_de": "m2"},
            {"id": "m2", "depende_de": "m1"},
            {"id": "m1", "depende_de": ""},
        ],
        "sitios_expedicion": [
            {
                "id": "s1",
                "salas": {
                    "a": {"conexiones": ["fantasma"], "salida": True},
                    "b": {"conexiones": [], "salida": False},
                },
            }
        ],
    }
    errores = lint_mods.auditar_mod(datos)
    assert any("duplicado" in e for e in errores)
    assert any("ciclo" in e for e in errores)
    assert any("fantasma" in e for e in errores)
    assert any("no tiene conexiones" in e for e in errores)


def test_mod_valido_sin_errores_y_roundtrip_json():
    datos = {
        "misiones": [{"id": "m1", "depende_de": []}, {"id": "m2", "depende_de": ["m1"]}],
        "sitios_expedicion": [
            {
                "id": "s1",
                "salas": {
                    "entrada": {"conexiones": ["camara"], "salida": True},
                    "camara": {"conexiones": ["entrada"], "salida": False},
                },
            }
        ],
    }
    assert lint_mods.auditar_mod(datos) == []
    assert lint_mods.comprobar_ida_y_vuelta_json(datos) is True


def test_comprobar_acciones_mod():
    errs = lint_mods.auditar_mod({"acciones_mod": [{"id": "a1", "texto": "", "coste_dinero": -5}]})
    assert any("falta id o texto" in e for e in errs)
    assert any("coste_dinero negativo" in e for e in errs)


def test_modelo_comprobar_integra_revision_cruzada():
    from editor import modelo
    mod = modelo.Mod()
    mod.secciones["misiones"] = [{"id": "m1", "depende_de": "m2"}, {"id": "m2", "depende_de": "m1"}]
    errores, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert any("Revisión cruzada" in e and "ciclo" in e for e in errores)

def test_coste_no_numerico_en_acciones_mod():
    errs = lint_mods.auditar_mod({"acciones_mod": [{"id": "a2", "texto": "Ok", "coste_dinero": "abc"}]})
    assert any("no numérico" in e for e in errs)
