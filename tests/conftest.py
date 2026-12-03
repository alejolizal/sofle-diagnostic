import sys

import pytest


@pytest.fixture(autouse=True)
def isolate_hidraw(monkeypatch):
    # Las pruebas que simulan el módulo hid deben seguir aisladas en Linux con hidraw instalado.
    monkeypatch.setitem(sys.modules, "hidraw", None)
