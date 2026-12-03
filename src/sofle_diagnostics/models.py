import platform
from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, computed_field


class Side(StrEnum):
    left = "left"
    right = "right"


class CableState(StrEnum):
    connected = "conectado"
    disconnected = "desconectado"
    unknown = "desconocido"


class Setup(BaseModel):
    """Condiciones declaradas por la persona que identifica la colección."""

    keyboard: str | None = None
    side: Side | None = None
    usb_location: str | None = None
    trs: CableState = CableState.unknown


class HidCollection(BaseModel):
    device_id: str | None
    path: str | None
    vendor_id: int
    product_id: int
    manufacturer: str | None
    product: str | None
    serial_number: str | None
    interface_number: int | None
    usage_page: int | None
    usage: int | None
    bus_type: int | None

    @computed_field
    @property
    def raw_hid_hint(self) -> str:
        if self.usage_page is None or self.usage is None:
            return "indeterminado"
        if (self.usage_page, self.usage) == (0xFF60, 0x61):
            return "candidata"
        return "otra colección"


class DiscoveryReport(BaseModel):
    schema_version: Literal[1] = 1
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    host_system: str = Field(default_factory=platform.system)
    command: Literal["scan", "inspect"]
    selected_id: str | None = None
    setup: Setup | None = None
    collections: list[HidCollection] = Field(default_factory=list)
    result: str
    status: Literal["confirmado", "por verificar"]
    changes: list[str] = Field(default_factory=list)
    next_step: str
