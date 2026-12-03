from rich.console import Console
from rich.table import Table
from rich.text import Text

from .models import DiscoveryReport


def display(value: object | None) -> Text:
    return Text("—" if value is None else str(value))


def hex_id(value: int | None) -> str | None:
    return None if value is None else f"0x{value:04X}"


def show(report: DiscoveryReport) -> None:
    console = Console()
    console.print(Text(report.result))
    if not report.collections:
        console.print(Text(report.next_step))
        return
    if report.command == "inspect":
        device = report.collections[0]
        table = Table("Campo", "Valor")
        fields = {
            "ID de selección": device.device_id,
            "Ruta del sistema": device.path,
            "VID": hex_id(device.vendor_id),
            "PID": hex_id(device.product_id),
            "Fabricante": device.manufacturer,
            "Producto": device.product,
            "Serie": device.serial_number,
            "Interfaz": device.interface_number,
            "Página de uso": hex_id(device.usage_page),
            "Uso": hex_id(device.usage),
            "Bus HIDAPI": device.bus_type,
            "Raw HID según usos QMK": device.raw_hid_hint,
        }
        for name, value in fields.items():
            table.add_row(name, display(value))
    else:
        table = Table("ID de selección", "VID:PID", "Producto", "Interfaz", "Raw HID")
        for device in report.collections:
            table.add_row(
                display(device.device_id),
                f"{device.vendor_id:04X}:{device.product_id:04X}",
                display(device.product),
                display(device.interface_number),
                device.raw_hid_hint,
            )
    console.print(table)
