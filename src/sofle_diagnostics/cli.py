import json
from pathlib import Path
from typing import Annotated

import typer

from .diagnostics.discovery import discover
from .diagnostics.guided import run_guide
from .models import CableState, DiscoveryReport, Setup, Side
from .reporting import show

app = typer.Typer(help="Descubrimiento pasivo de colecciones HID.", add_completion=False)
JsonOption = Annotated[
    bool, typer.Option("--json", help="Emite únicamente JSON por la salida estándar.")
]
OutputOption = Annotated[
    Path | None, typer.Option("--output", help="Guarda el informe JSON en un archivo nuevo UTF-8.")
]


def present(report: DiscoveryReport, as_json: bool, output: Path | None) -> None:
    if output is not None:
        try:
            with output.open("x", encoding="utf-8") as stream:
                stream.write(report.model_dump_json(indent=2) + "\n")
        except FileExistsError:
            typer.echo("El archivo de salida ya existe. Elige otro nombre.", err=True)
            raise typer.Exit(1) from None
        except OSError as exc:
            typer.echo(f"No se pudo guardar el informe ({exc}).", err=True)
            raise typer.Exit(1) from exc

    if as_json:
        # ASCII también se puede redirigir en terminales con una página de códigos antigua.
        typer.echo(json.dumps(report.model_dump(mode="json"), indent=2))
    elif report.status == "por verificar":
        typer.echo(report.result, err=True)
    else:
        show(report)
    if report.status == "por verificar":
        raise typer.Exit(1)


@app.command()
def scan(as_json: JsonOption = False, output: OutputOption = None) -> None:
    """Enumera las colecciones HID visibles en este equipo."""
    present(discover("scan", None, None), as_json, output)


@app.command()
def inspect(
    device: Annotated[str, typer.Option("--device", help="ID exacto mostrado por scan.")],
    as_json: JsonOption = False,
    output: OutputOption = None,
    side: Annotated[
        Side | None, typer.Option(help="Mitad física del ZoneKeyboards blanco.")
    ] = None,
    usb_location: Annotated[
        str | None, typer.Option(help="Ubicación física del puerto USB.")
    ] = None,
    trs: Annotated[
        CableState, typer.Option(help="Estado físico del cable entre mitades.")
    ] = CableState.unknown,
) -> None:
    """Selecciona una colección del inventario actual y muestra sus metadatos."""
    if not device or not device.strip():
        typer.echo("Indica el ID de la colección con --device.", err=True)
        raise typer.Exit(2)
    setup = Setup(
        keyboard="ZoneKeyboards Sofle RGB ZK blanco" if side else None,
        side=side,
        usb_location=usb_location,
        trs=trs,
    )
    present(discover("inspect", device, setup), as_json, output)


@app.command("guia")
def guide(
    left_only: Annotated[
        bool,
        typer.Option(
            "--solo-izquierda",
            help="Registra el inventario de referencia y la mitad izquierda aislada.",
        ),
    ] = False,
    right_only: Annotated[
        bool,
        typer.Option(
            "--solo-derecha",
            help="Registra el inventario de referencia y la mitad derecha aislada.",
        ),
    ] = False,
    output_dir: Annotated[
        Path | None, typer.Option("--output-dir", help="Carpeta donde guardar las sesiones.")
    ] = None,
) -> None:
    """Guía la conexión de cada mitad y registra inventarios y observaciones."""
    if left_only and right_only:
        raise typer.BadParameter("Elige una sola mitad o usa guia sin opciones para probar ambas.")
    only_side = None
    if left_only:
        only_side = Side.left
    elif right_only:
        only_side = Side.right
    try:
        run_guide(output_dir or Path.home() / "SofleDiagnostics" / "informes", only_side=only_side)
    except OSError as exc:
        typer.echo(f"No se pudo guardar la sesión ({exc}).", err=True)
        raise typer.Exit(1) from exc
