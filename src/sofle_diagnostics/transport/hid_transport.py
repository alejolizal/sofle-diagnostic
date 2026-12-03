"""Única frontera de la aplicación con HIDAPI."""

import sys
from importlib import import_module


class DiscoveryError(Exception):
    """La operación de descubrimiento o selección no pudo completarse."""


def enumerate_hid() -> list[dict]:
    try:
        if sys.platform.startswith("linux"):
            try:
                backend = import_module("hidraw")
            except ModuleNotFoundError as exc:
                if exc.name != "hidraw":
                    raise
                backend = import_module("hid")
        else:
            backend = import_module("hid")
    except (ImportError, OSError) as exc:
        raise DiscoveryError(
            "No se pudo cargar hidapi. Verifica la instalación del proyecto."
        ) from exc

    try:
        return backend.enumerate()
    except PermissionError as exc:
        raise DiscoveryError("El sistema denegó el permiso para enumerar HID.") from exc
    except (OSError, RuntimeError) as exc:
        raise DiscoveryError(f"Falló la enumeración HID del sistema ({exc}).") from exc
