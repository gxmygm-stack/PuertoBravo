"""Salida de voz y braille con Tolk, la biblioteca que habla con todos los lectores de pantalla de Windows.

Tolk (https://github.com/boz700908/tolk) detecta por su cuenta el lector activo (NVDA, JAWS, SuperNova, ZoomText, ZDSR,
BoyPCReader, ZDCloud, PC-Talker, Sense Reader, System Access, Window-Eyes y las notificaciones UIA) y, si no hay
ninguno, usa los motores de voz de Windows (OneCore y SAPI). Aquí se carga su DLL y se envuelve con la misma interfaz
que las salidas de accessible_output2 (is_active, speak, braille, silence), para que el juego y el editor la usen sin
cambios.

No se llaman Tolk_TrySAPI ni Tolk_PreferSAPI: los motores de reserva y su orden quedan como vienen de serie en Tolk.
Tampoco se tocan velocidad, tono ni volumen: cada lector usa los suyos.
"""
import ctypes
import os
import sys

from . import rutas


class NoDisponible(Exception):
    """No está Tolk.dll, no se puede cargar o no tiene las funciones que usa el juego."""


def ruta_dll():
    """Dónde está Tolk.dll: en la compilación, lib/tolk; desde el código fuente, en terceros/tolk/x64."""
    if getattr(sys, "frozen", False):
        return os.path.join(rutas.base(), "lib", "tolk", "Tolk.dll")
    return os.path.join(rutas.base(), "terceros", "tolk", "x64", "Tolk.dll")


class _Dll:
    """Las funciones de Tolk.dll que usa el juego, con sus tipos de C (la DLL usa __cdecl)."""

    def __init__(self, ruta):
        if not os.path.isfile(ruta):
            raise NoDisponible("No está Tolk.dll en %s" % ruta)
        self._carpeta = None
        try:
            if hasattr(os, "add_dll_directory"):
                self._carpeta = os.add_dll_directory(os.path.dirname(ruta))
            self._dll = ctypes.CDLL(ruta)
            self._preparar()
        except (OSError, AttributeError) as e:
            raise NoDisponible("No se pudo cargar Tolk.dll: %s" % e) from e

    def _preparar(self):
        # A propósito no se enlazan Tolk_TrySAPI ni Tolk_PreferSAPI: los valores de serie de Tolk (reserva activada y
        # sin preferir SAPI) hacen que el lector de pantalla activo tenga prioridad y dejan la voz de Windows al final.
        d = self._dll
        d.Tolk_Load.argtypes = []
        d.Tolk_Load.restype = None
        d.Tolk_IsLoaded.argtypes = []
        d.Tolk_IsLoaded.restype = ctypes.c_bool
        d.Tolk_DetectScreenReader.argtypes = []
        d.Tolk_DetectScreenReader.restype = ctypes.c_wchar_p
        d.Tolk_HasSpeech.argtypes = []
        d.Tolk_HasSpeech.restype = ctypes.c_bool
        d.Tolk_HasBraille.argtypes = []
        d.Tolk_HasBraille.restype = ctypes.c_bool
        d.Tolk_Speak.argtypes = [ctypes.c_wchar_p, ctypes.c_bool]
        d.Tolk_Speak.restype = ctypes.c_bool
        d.Tolk_Braille.argtypes = [ctypes.c_wchar_p]
        d.Tolk_Braille.restype = ctypes.c_bool
        d.Tolk_IsSpeaking.argtypes = []
        d.Tolk_IsSpeaking.restype = ctypes.c_bool
        d.Tolk_Silence.argtypes = []
        d.Tolk_Silence.restype = ctypes.c_bool

    def load(self):
        self._dll.Tolk_Load()

    def is_loaded(self):
        return bool(self._dll.Tolk_IsLoaded())

    def detect(self):
        return self._dll.Tolk_DetectScreenReader() or None

    def has_speech(self):
        return bool(self._dll.Tolk_HasSpeech())

    def has_braille(self):
        return bool(self._dll.Tolk_HasBraille())

    def speak(self, texto, interrumpir):
        return bool(self._dll.Tolk_Speak(texto, bool(interrumpir)))

    def braille(self, texto):
        return bool(self._dll.Tolk_Braille(texto))

    def is_speaking(self):
        return bool(self._dll.Tolk_IsSpeaking())

    def silence(self):
        return bool(self._dll.Tolk_Silence())


class Tolk:
    """Tolk cargado en el proceso. Se usa desde el hilo de la voz: Tolk no es seguro entre hilos."""

    def __init__(self, lib=None, ruta=None):
        self.lib = lib if lib is not None else _Dll(ruta or ruta_dll())
        if not self.lib.is_loaded():
            self.lib.load()
        if not self.lib.is_loaded():
            raise NoDisponible("Tolk no se pudo iniciar")

    def lector(self):
        """Nombre del lector de pantalla activo o, si no hay ninguno, del motor de voz de Windows; None si no hay."""
        return self.lib.detect()

    def activo(self):
        return self.lib.is_loaded() and bool(self.lib.detect())

    def hablar(self, texto, interrumpir=False):
        return self.lib.speak(texto, interrumpir)

    def braille(self, texto):
        return self.lib.braille(texto)

    def callar(self):
        return self.lib.silence()

    def hablando(self):
        return self.lib.is_speaking()

    def tiene_voz(self):
        return self.lib.has_speech()

    def tiene_braille(self):
        return self.lib.has_braille()


class SalidaTolk:
    """Salida compatible con accessible_output2: habla, escribe braille y calla por Tolk sin tocar sus preferencias."""

    name = "tolk"

    def __init__(self, lib=None, ruta=None):
        self.tolk = Tolk(lib=lib, ruta=ruta)

    def is_active(self):
        try:
            return self.tolk.activo()
        except (OSError, AttributeError, TypeError, ValueError):
            return False

    def nombre_lector(self):
        try:
            return self.tolk.lector()
        except (OSError, AttributeError, TypeError, ValueError):
            return None

    def speak(self, texto, interrupt=False):
        return self.tolk.hablar(texto, interrupt)

    def braille(self, texto):
        return self.tolk.braille(texto)

    def silence(self):
        return self.tolk.callar()

    def callar(self):
        return self.silence()

    def is_system_output(self):
        return False