import json
import sys
from datetime import datetime
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from sofle_diagnostics.cli import app
from sofle_diagnostics.diagnostics.discovery import describe


@pytest.fixture
def backend(monkeypatch):
    rows = [
        dict(
            path=b"hid#zk-kbd",
            vendor_id=0x1234,
            product_id=0x5678,
            interface_number=0,
            usage_page=1,
            usage=6,
            product_string="[ZK] blanco",
        ),
        dict(
            path=b"hid#zk-raw\xff",
            vendor_id=0x1234,
            product_id=0x5678,
            interface_number=2,
            usage_page=0xFF60,
            usage=0x61,
            manufacturer_string="Fabricante simulado",
            product_string="Teclado de prueba",
            serial_number="Serie de prueba",
            bus_type=1,
        ),
    ]
    calls = []

    def enumerate_rows():
        calls.append("enumerate")
        return rows.copy()

    # Solo existe enumerate: cualquier intento de abrir o enviar un reporte falla.
    monkeypatch.setitem(sys.modules, "hid", SimpleNamespace(enumerate=enumerate_rows))
    return rows, calls


runner = CliRunner()


def run_json(*args, code=0):
    result = runner.invoke(app, [*args, "--json"])
    assert result.exit_code == code, (result.output, result.exception)
    return json.loads(result.stdout)


def test_scan_keeps_collections_and_limits_hardware_calls(backend):
    rows, calls = backend
    report = run_json("scan")
    assert calls == ["enumerate"]
    assert report["schema_version"] == 1
    assert datetime.fromisoformat(report["timestamp"]).utcoffset().total_seconds() == 0
    assert report["setup"] is None
    assert report["changes"] == []
    assert report["status"] == "confirmado"
    keyboard, raw = sorted(report["collections"], key=lambda item: item["interface_number"])
    assert keyboard["device_id"] != raw["device_id"]
    assert raw["raw_hid_hint"] == "candidata"
    assert keyboard["raw_hid_hint"] == "otra colección"
    assert keyboard["interface_number"] == 0
    assert raw["path"].endswith(r"\xff")
    rows.reverse()
    assert report["collections"] == run_json("scan")["collections"]


def test_selection_and_export(backend, tmp_path):
    _, calls = backend
    raw = next(row for row in run_json("scan")["collections"] if row["raw_hid_hint"] == "candidata")
    target = tmp_path / "derecha.json"
    saved = run_json(
        "inspect",
        "--device",
        raw["device_id"],
        "--side",
        "right",
        "--usb-location",
        "Puerto A",
        "--trs",
        "desconectado",
        "--output",
        str(target),
    )
    assert calls == ["enumerate", "enumerate"]
    assert saved == json.loads(target.read_text(encoding="utf-8"))
    assert saved["setup"] == {
        "keyboard": "ZoneKeyboards Sofle RGB ZK blanco",
        "side": "right",
        "usb_location": "Puerto A",
        "trs": "desconectado",
    }
    assert saved["selected_id"] == raw["device_id"]
    assert saved["collections"] == [raw]


def test_scan_empty(backend):
    rows, _ = backend
    rows.clear()
    assert run_json("scan")["collections"] == []


def test_missing_and_ambiguous_id(backend):
    rows, _ = backend
    chosen = run_json("scan")["collections"][0]["device_id"]
    rows.extend(rows.copy())
    assert "ambiguo" in run_json("inspect", "--device", chosen, code=1)["result"]
    rows.clear()
    assert "enumeración actual" in run_json("inspect", "--device", chosen, code=1)["result"]


@pytest.mark.parametrize(
    "page,usage,hint",
    [
        (None, None, "indeterminado"),
        (0, 0, "indeterminado"),
        (0xFF60, 3, "otra colección"),
        (1, 0x61, "otra colección"),
    ],
)
def test_missing_metadata_and_partial_matches(page, usage, hint):
    item = describe(
        dict(vendor_id=1, product_id=2, interface_number=-1, usage_page=page, usage=usage)
    )
    assert item.raw_hid_hint == hint
    assert item.interface_number is item.serial_number is item.device_id is None


def test_collections_sharing_a_path(backend):
    rows, _ = backend
    rows[0]["path"] = rows[1]["path"]
    rows[0]["interface_number"] = rows[1]["interface_number"]
    assert len({r["device_id"] for r in run_json("scan")["collections"]}) == 2


def test_no_implicit_selection(backend):
    _, calls = backend
    result = runner.invoke(app, ["inspect"])
    assert result.exit_code == 2
    assert calls == []


@pytest.mark.parametrize(
    "error,expected", [(PermissionError(), "permiso"), (OSError("USB"), "USB")]
)
def test_backend_errors(monkeypatch, error, expected):
    def fail():
        raise error

    monkeypatch.setitem(sys.modules, "hid", SimpleNamespace(enumerate=fail))
    report = run_json("scan", code=1)
    assert report["status"] == "por verificar" and expected in report["result"]


def test_missing_hid_library(monkeypatch):
    monkeypatch.setitem(sys.modules, "hid", None)
    assert "cargar hidapi" in run_json("scan", code=1)["result"]


def test_existing_report(backend, tmp_path):
    target = tmp_path / "captura.json"
    target.write_text("original", encoding="utf-8")
    result = runner.invoke(app, ["scan", "--output", str(target)])
    assert result.exit_code == 1
    assert target.read_text(encoding="utf-8") == "original"


def test_console_tables(backend):
    chosen = run_json("scan")["collections"][0]["device_id"]
    for args, expected in [
        (["scan"], "[ZK] blanco"),
        (["inspect", "--device", chosen], "Página de uso"),
    ]:
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.exception
        assert expected in result.stdout


def test_linux_prefers_hidraw_for_usage_metadata(monkeypatch):
    from sofle_diagnostics.transport.hid_transport import enumerate_hid

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setitem(sys.modules, "hid", None)
    rows = [{"usage_page": 0xFF60, "usage": 0x61}]
    monkeypatch.setitem(sys.modules, "hidraw", SimpleNamespace(enumerate=lambda: rows))
    assert enumerate_hid() == rows
