"""Tolk como salida de voz: elige el lector de pantalla activo sin tocar sus preferencias y deja las salidas de
accessible_output2 como reserva."""
import ctypes
import os
import sys

import pytest

from juego import lector, lector_tolk


class _LibFalsa:
    """Lo que el juego usa de Tolk.dll: carga, detección, voz, braille y silencio."""

    def __init__(self, lector_activo="NVDA", cargada=False, se_carga=True, voz=True, braille=True):
        self.llamadas = []
        self._cargada = cargada
        self._se_carga = se_carga
        self._lector = lector_activo
        self._voz = voz
        self._braille = braille
        self.activa = True
        self.hablando_ahora = False

    def is_loaded(self):
        return self._cargada

    def load(self):
        self.llamadas.append(("load",))
        if self._se_carga:
            self._cargada = True

    def detect(self):
        return self._lector if self.activa else None

    def has_speech(self):
        return self._voz

    def has_braille(self):
        return self._braille

    def speak(self, texto, interrumpir):
        self.llamadas.append(("speak", texto, interrumpir))
        return True

    def braille(self, texto):
        self.llamadas.append(("braille", texto))
        return True

    def is_speaking(self):
        return self.hablando_ahora

    def silence(self):
        self.llamadas.append(("silence",))
        return True


class _TolkFalso:
    name = "tolk"
    activos = True
    falla_al_hablar = False
    instancias = []

    def __init__(self):
        type(self).instancias.append(self)
        self.dicho, self.braille_dicho, self.callado = [], [], 0
        self.lector = "NVDA"

    def is_active(self):
        return type(self).activos

    def nombre_lector(self):
        return self.lector

    def speak(self, texto, interrupt=False):
        if type(self).falla_al_hablar:
            raise OSError("Tolk ha dejado de hablar")
        self.dicho.append((texto, interrupt))
        return True

    def braille(self, texto):
        self.braille_dicho.append(texto)
        return True

    def silence(self):
        self.callado += 1
        return True

    def callar(self):
        return self.silence()


class _ReservaFalsa:
    name = "sapi5"
    instancias = []

    def __init__(self):
        type(self).instancias.append(self)
        self.dicho, self.braille_dicho, self.callado = [], [], 0

    def is_active(self):
        return True

    def speak(self, texto, interrupt=False):
        self.dicho.append((texto, interrupt))

    def braille(self, texto):
        self.braille_dicho.append(texto)

    def silence(self):
        self.callado += 1


@pytest.fixture(autouse=True)
def _falsos_limpios():
    _TolkFalso.activos = True
    _TolkFalso.falla_al_hablar = False
    _TolkFalso.instancias = []
    _ReservaFalsa.instancias = []
    yield


def test_tolk_carga_la_dll_solo_si_no_estaba_cargada():
    lib = _LibFalsa(cargada=False)
    lector_tolk.Tolk(lib=lib)
    assert lib.llamadas == [("load",)]
    lib2 = _LibFalsa(cargada=True)
    lector_tolk.Tolk(lib=lib2)
    assert lib2.llamadas == []


def test_si_tolk_no_queda_cargado_se_avisa_como_no_disponible():
    lib = _LibFalsa(cargada=False, se_carga=False)
    with pytest.raises(lector_tolk.NoDisponible):
        lector_tolk.Tolk(lib=lib)


def test_tolk_habla_braille_y_calla_por_sus_funciones_de_serie():
    lib = _LibFalsa(lector_activo="JAWS", cargada=True)
    t = lector_tolk.Tolk(lib=lib)
    assert t.activo() is True and t.lector() == "JAWS"
    assert t.tiene_voz() is True and t.tiene_braille() is True
    assert t.hablar("Hola", True) is True and t.hablar("Sigo") is True
    assert t.braille("Hola") is True
    lib.hablando_ahora = True
    assert t.hablando() is True
    assert t.callar() is True
    assert lib.llamadas == [("speak", "Hola", True), ("speak", "Sigo", False), ("braille", "Hola"), ("silence",)]
    lib.activa = False
    assert t.activo() is False and t.lector() is None


def test_si_no_hay_lector_tolk_no_esta_activo():
    lib = _LibFalsa(lector_activo=None, cargada=True)
    s = lector_tolk.SalidaTolk(lib=lib)
    assert s.is_active() is False and s.nombre_lector() is None


def test_la_salida_tolk_es_compatible_con_accessible_output2():
    lib = _LibFalsa(lector_activo="NVDA", cargada=True)
    s = lector_tolk.SalidaTolk(lib=lib)
    assert s.is_active() is True and s.nombre_lector() == "NVDA"
    assert s.is_system_output() is False
    s.speak("Buenos días", interrupt=True)
    s.braille("Buenos días")
    s.silence()
    assert lib.llamadas == [("speak", "Buenos días", True), ("braille", "Buenos días"), ("silence",)]


def test_una_dll_rota_no_tumba_la_salida():
    class _Rota(_LibFalsa):
        def detect(self):
            raise OSError("la DLL se ha descargado")

    s = lector_tolk.SalidaTolk(lib=_Rota(cargada=True))
    assert s.is_active() is False and s.nombre_lector() is None


def test_ruta_de_tolk_en_el_repositorio():
    ruta = lector_tolk.ruta_dll()
    assert os.path.basename(ruta) == "Tolk.dll"
    assert os.path.isfile(ruta)
    assert os.path.isfile(os.path.join(os.path.dirname(ruta), "nvdaControllerClient64.dll"))


def test_ruta_de_tolk_en_la_version_compilada(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(lector_tolk.rutas, "base", lambda: os.path.join(os.sep, "Juego"))
    assert lector_tolk.ruta_dll() == os.path.join(os.sep, "Juego", "lib", "tolk", "Tolk.dll")


def test_sin_dll_tolk_no_esta_disponible(tmp_path):
    with pytest.raises(lector_tolk.NoDisponible):
        lector_tolk.SalidaTolk(ruta=str(tmp_path / "Tolk.dll"))


@pytest.mark.skipif(sys.platform != "win32", reason="Tolk es una biblioteca de Windows")
def test_la_dll_oficial_de_tolk_se_carga_con_sus_funciones():
    dll = lector_tolk._Dll(lector_tolk.ruta_dll())
    assert dll._dll.Tolk_Speak.restype is ctypes.c_bool
    assert dll._dll.Tolk_Braille.restype is ctypes.c_bool
    assert dll._dll.Tolk_DetectScreenReader.restype is ctypes.c_wchar_p
    assert isinstance(dll.is_loaded(), bool)


def test_crear_salida_usa_tolk_primero_y_deja_la_reserva(monkeypatch):
    monkeypatch.setattr(lector_tolk, "SalidaTolk", _TolkFalso)
    monkeypatch.setattr(lector, "_clases", lambda: [_ReservaFalsa])
    s = lector.crear_salida()
    assert [type(o).name for o in s.outputs] == ["tolk", "sapi5"]
    assert s.get_first_available_output() is s.outputs[0]
    s.speak("Hola", interrupt=True)
    s.braille("Hola")
    s.callar()
    assert s.outputs[0].dicho == [("Hola", True)] and s.outputs[0].braille_dicho == ["Hola"]
    assert s.outputs[0].callado == 1
    assert s.outputs[1].dicho == [] and s.outputs[1].callado == 0


def test_si_tolk_no_esta_se_usa_accessible_output2_sin_borrar_la_cache(monkeypatch):
    class _SinTolk:
        name = "tolk"

        def __init__(self):
            raise lector_tolk.NoDisponible("no está Tolk.dll")

    def _no_borrar(*a, **k):
        raise AssertionError("No se debe borrar la caché de COM por que falte Tolk")

    avisos = []
    monkeypatch.setattr(lector_tolk, "SalidaTolk", _SinTolk)
    monkeypatch.setattr(lector, "_clases", lambda: [_ReservaFalsa])
    monkeypatch.setattr(lector, "borrar_cache_com", _no_borrar)
    s = lector.crear_salida(avisar=lambda *a: avisos.append(a))
    assert [type(o).name for o in s.outputs] == ["sapi5"]
    s.speak("Hola")
    assert s.outputs[0].dicho == [("Hola", False)] and avisos == []


def test_si_tolk_no_detecta_lector_se_pasa_a_la_reserva(monkeypatch):
    _TolkFalso.activos = False
    monkeypatch.setattr(lector_tolk, "SalidaTolk", _TolkFalso)
    monkeypatch.setattr(lector, "_clases", lambda: [_ReservaFalsa])
    s = lector.crear_salida()
    s.speak("Hola")
    assert s.outputs[0].dicho == [] and s.outputs[1].dicho == [("Hola", False)]


def test_si_tolk_falla_al_hablar_se_reabre_y_se_pasa_a_la_reserva(monkeypatch):
    _TolkFalso.falla_al_hablar = True
    avisos = []
    monkeypatch.setattr(lector_tolk, "SalidaTolk", _TolkFalso)
    monkeypatch.setattr(lector, "_clases", lambda: [_ReservaFalsa])
    s = lector.crear_salida(avisar=lambda *a: avisos.append(a))
    s.speak("Hola")
    assert len(_TolkFalso.instancias) == 2                     # la primera y la que se abre para volver a probar
    assert s.outputs[1].dicho == [("Hola", False)]
    assert avisos and avisos[0][0] == "tolk"