"""Comprueba los nuevos condimentos, bebidas y 18 recetas en data/datos/vida.json."""
import json
import os
from pathlib import Path

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

RAIZ = Path(__file__).resolve().parent.parent
VIDA = RAIZ / "data" / "datos" / "vida.json"


def _cargar():
    with open(VIDA, encoding="utf-8") as f:
        return json.load(f)


def test_condimentos_bebidas_y_recetas_presentes():
    d = _cargar()
    prods = {x["id"] for x in d["productos"]}
    recs = {x["id"] for x in d["recetas"]}
    pasillos = {x["id"] for x in d["pasillos"]}

    esperados_prod = {
        "sal", "vinagre", "aceite_oliva", "pimenton", "azafran", "hierbas",
        "mostaza", "mayonesa", "pesto", "encurtidos", "miel",
        "te_hierbas", "te_menta", "te_manzanilla", "refresco_sirope", "aguardiente",
    }
    assert esperados_prod.issubset(prods)
    assert len(d["recetas"]) >= 29
    assert {"gazpacho_casero", "sopa_ajo", "arroz_azafran", "pasta_pesto", "cena_rural_completa"}.issubset(recs)

    for p in d["productos"]:
        assert p["pasillo"] in pasillos, f"Pasillo desconocido: {p['pasillo']}"
    for r in d["recetas"]:
        for ing in r["ingredientes"]:
            assert ing in prods, f"Ingrediente {ing} de receta {r['id']} no existe en productos"


def test_ids_sin_duplicados():
    d = _cargar()
    for seccion in ("productos", "recetas"):
        ids = [x["id"] for x in d[seccion]]
        assert len(ids) == len(set(ids)), f"IDs duplicados en {seccion}"
