import json
import sys
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from sofle_diagnostics.cli import app


def read_session(parent):
    (path,) = parent.glob("sesion-*/sesion.json")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("cable", ["1", "2"])
def test_guided_session(tmp_path, monkeypatch, cable):
    device = dict(path=b"zk-stub", vendor_id=1, product_id=2, usage_page=0xFF60, usage=0x61)
    inventories = iter([[device], [], [device], [device]])
    monkeypatch.setitem(sys.modules, "hid", SimpleNamespace(enumerate=lambda: next(inventories)))
    answers = ["Puerto A", cable, "3", "1", "1"]
    if cable == "1":
        answers += ["1", "1", "1"]
    answers += ["", "", "3", "1", "1", "", "1", "1", "1"]
    result = CliRunner().invoke(
        app, ["guia", "--output-dir", str(tmp_path)], input="\n".join(answers) + "\n"
    )
    assert result.exit_code == 0, (result.output, result.exception)
    report = read_session(tmp_path)
    assert report["usb_location"] == "Puerto A"
    assert report["state"] == "finalizada"
    initial, baseline, right, left = report["steps"]
    assert initial["trs"] == ("conectado" if cable == "1" else "desconectado")
    assert ("izquierda" in initial["observations"]) == (cable == "1")
    assert baseline["usb_side"] is None and not baseline["inventory"]["collections"]
    assert len(baseline["ids_removed_since_initial"]) == 1
    assert right["ids_added_since_baseline"] == baseline["ids_removed_since_initial"]
    assert right["observations"]["derecha"]["rgb"]["value"] == "efecto en movimiento"
    assert left["observations"]["izquierda"]["rgb"]["value"] == "apagado"
    assert left["observations"]["izquierda"]["rgb"]["source"] == "operador"


def test_partial_answers_survive_interruption(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "hid", SimpleNamespace(enumerate=lambda: []))
    result = CliRunner().invoke(
        app, ["guia", "--output-dir", str(tmp_path)], input="Puerto B\n2\n5\n"
    )
    assert result.exit_code == 1
    report = read_session(tmp_path)
    assert report["state"] == "interrumpida"
    (initial,) = report["steps"]
    assert initial["observations"]["derecha"]["rgb"]["value"] == "sin comprobar"
    assert "oled" not in initial["observations"]["derecha"]


@pytest.mark.parametrize("label,side", [("izquierda", "left"), ("derecha", "right")])
def test_single_side_collects_baseline_and_selected_side(tmp_path, monkeypatch, label, side):
    device = dict(path=b"zk-simulado", vendor_id=1, product_id=2, usage_page=0xFF60, usage=0x61)
    inventories = iter([[], [device]])
    monkeypatch.setitem(sys.modules, "hid", SimpleNamespace(enumerate=lambda: next(inventories)))
    result = CliRunner().invoke(
        app,
        ["guia", f"--solo-{label}", "--output-dir", str(tmp_path)],
        input="Puerto de prueba\n\n\n1\n1\n1\n",
    )
    assert result.exit_code == 0, (result.output, result.exception)
    baseline, isolated = read_session(tmp_path)["steps"]
    assert baseline["usb_side"] is None
    assert isolated["stage"] == f"{label} aislada"
    assert isolated["usb_side"] == side and isolated["trs"] == "desconectado"
    assert isolated["observations"][label]["rgb"]["value"] == "apagado"
    assert len(isolated["ids_added_since_baseline"]) == 1


def test_conflicting_sides_do_not_start_session(tmp_path):
    result = CliRunner().invoke(
        app, ["guia", "--solo-izquierda", "--solo-derecha", "--output-dir", str(tmp_path)]
    )
    assert result.exit_code == 2
    assert "Elige una sola mitad" in result.output
    assert not list(tmp_path.iterdir())
