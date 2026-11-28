"""Aísla las pruebas de la vista de dependencias serie no instaladas.

El paquete ``flask_serial`` importa ``serial`` al cargarse. Este módulo
instala un stub mínimo solo cuando pyserial no está disponible, para que
las pruebas de la vista puedan ejecutarse sin hardware ni pyserial.
"""
from __future__ import annotations

import sys
import types

try:  # pragma: no cover - depende del entorno
    import serial  # noqa: F401
except ImportError:  # pragma: no cover - entorno sin pyserial
    serial = types.ModuleType("serial")

    class Serial:  # noqa: D401 - stub mínimo para importación
        """Stub sin comportamiento de puerto."""

    serial.Serial = Serial

    serialutil = types.ModuleType("serial.serialutil")

    class SerialException(Exception):
        """Stub de la excepción de pyserial."""

    serialutil.SerialException = SerialException
    serial.serialutil = serialutil

    sys.modules["serial"] = serial
    sys.modules["serial.serialutil"] = serialutil
