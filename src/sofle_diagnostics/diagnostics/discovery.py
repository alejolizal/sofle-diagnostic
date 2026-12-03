from hashlib import sha256
from typing import Literal

from ..models import DiscoveryReport, HidCollection, Setup
from ..transport.hid_transport import DiscoveryError, enumerate_hid


def describe(row: dict) -> HidCollection:
    path = row.get("path")
    interface = row.get("interface_number")
    page = row.get("usage_page") or None
    usage = row.get("usage") or None
    vendor = row["vendor_id"]
    product = row["product_id"]
    device_id = None
    if path:
        # La ruta es opaca. Los usos distinguen colecciones que comparten ruta.
        fields = f"{vendor}/{product}/{interface}/{page}/{usage}/".encode("ascii")
        device_id = sha256(fields + path).hexdigest()[:16]
    return HidCollection(
        device_id=device_id,
        path=path.decode("utf-8", errors="backslashreplace") if path else None,
        vendor_id=vendor,
        product_id=product,
        manufacturer=row.get("manufacturer_string") or None,
        product=row.get("product_string") or None,
        serial_number=row.get("serial_number") or None,
        interface_number=interface if interface is not None and interface >= 0 else None,
        usage_page=page,
        usage=usage,
        bus_type=row.get("bus_type"),
    )


def discover(
    command: Literal["scan", "inspect"], device_id: str | None, setup: Setup | None
) -> DiscoveryReport:
    try:
        collections = [describe(row) for row in enumerate_hid()]
        if command == "inspect":
            collections = [
                item for item in collections if item.device_id == device_id and device_id
            ]
            if not collections:
                raise DiscoveryError("El ID no figura en la enumeración actual. Repite sofle scan.")
            if len(collections) != 1:
                raise DiscoveryError("El ID es ambiguo. Aísla la mitad y repite sofle scan.")
        next_step = "Identifica la colección de la mitad conectada."
        if not collections:
            next_step = "Verifica la conexión USB y repite el inventario."
        elif command == "inspect":
            next_step = "Conserva la captura y registra la otra mitad bajo las mismas condiciones."
        return DiscoveryReport(
            command=command,
            selected_id=device_id,
            setup=setup,
            collections=sorted(collections, key=lambda item: item.device_id or ""),
            status="confirmado",
            result=f"Colecciones HID visibles: {len(collections)}.",
            next_step=next_step,
        )
    except DiscoveryError as exc:
        return DiscoveryReport(
            command=command,
            selected_id=device_id,
            setup=setup,
            result=str(exc),
            status="por verificar",
            next_step="Revisa el mensaje y repite el inventario.",
        )
