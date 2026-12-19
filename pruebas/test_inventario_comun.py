"""Pruebas unitarias de inventario_comun (contenedores, transferencia y efectos)."""
import os
from types import SimpleNamespace

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("PUERTOBRAVO_SIN_PAUSA", "1")

from juego import inventario_comun
from juego.estado_inventario_comun import EstadoInventarioComun


def test_contenedores_transferencia_y_efectos():
    j = SimpleNamespace(inventario_comun=EstadoInventarioComun(), salud=70)
    p = SimpleNamespace(j=j, cfg=SimpleNamespace(inventario_comun=True), decir=lambda m: None)
    inventario_comun.registrar_articulos([{"id": "botiquin_mod", "efectos": {"salud": 15}}])

    assert inventario_comun.anadir(p, "almacen_mod", "botiquin_mod", 3) is True
    assert inventario_comun.cantidad_en(p, "almacen_mod", "botiquin_mod") == 3
    assert inventario_comun.transferir(p, "almacen_mod", "maletero", "botiquin_mod", 2) is True
    assert inventario_comun.cantidad_en(p, "almacen_mod", "botiquin_mod") == 1
    assert inventario_comun.cantidad_en(p, "maletero", "botiquin_mod") == 2
    assert inventario_comun.usar(p, "maletero", "botiquin_mod") is True
    assert j.salud == 85


def test_cantidades_invalidas_y_peso():
    j = SimpleNamespace(inventario_comun=EstadoInventarioComun(), salud=70)
    p = SimpleNamespace(j=j, cfg=SimpleNamespace(inventario_comun=True), decir=lambda m: None)
    assert inventario_comun.anadir(p, "bolsa", "x", -3) is False
    assert inventario_comun.anadir(p, "bolsa", "x", 2, {"peso": 1.5}) is True
    assert inventario_comun.peso_en(p, "bolsa") == 3.0
