"""Sesión guiada con inventarios HID pasivos y observaciones del operador."""

import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import mkdtemp

import typer

from ..models import DiscoveryReport, Side
from .discovery import discover


def choose(question: str, options: list[str]) -> str:
    for number, option in enumerate(options, start=1):
        typer.echo(f"  {number}. {option}")
    while True:
        answer = typer.prompt(question, type=str).strip()
        if answer in {str(i) for i in range(1, len(options) + 1)}:
            return options[int(answer) - 1]
        typer.echo(f"Escribe un número del 1 al {len(options)}.")


def timestamp() -> str:
    return datetime.now(UTC).isoformat()


class GuidedSession:
    def __init__(self, parent: Path):
        parent.mkdir(parents=True, exist_ok=True)
        prefix = datetime.now().strftime("sesion-%Y%m%d-%H%M%S-")
        self.path = Path(mkdtemp(prefix=prefix, dir=parent)) / "sesion.json"
        self.record = {
            "schema_version": 1,
            "keyboard": "ZoneKeyboards Sofle RGB ZK blanco",
            "started_at": timestamp(),
            "state": "en curso",
            "usb_location": None,
            "steps": [],
        }
        self.save()

    def save(self) -> None:
        draft = self.path.with_suffix(".tmp")
        draft.write_text(
            json.dumps(self.record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        draft.replace(self.path)

    def capture(
        self, stage: str, side: str | None, cable: str, expected: str
    ) -> tuple[dict, DiscoveryReport]:
        report = discover("scan", None, None)
        step = {
            "stage": stage,
            "usb_side": side,
            "trs": cable,
            "expected": expected,
            "inventory": report.model_dump(mode="json"),
            "observations": {},
        }
        self.record["steps"].append(step)
        self.save()
        typer.echo(report.result)
        if report.status == "por verificar":
            typer.echo("El error quedó registrado. Puedes continuar con la observación física.")
        return step, report

    def observe(self, step: dict, side: str) -> None:
        typer.echo(f"Observa solo la mitad {side}. Registra lo que ves ahora.")
        readings = step["observations"].setdefault(side, {})
        typer.echo(
            "Para comprobar una tecla, pulsa una letra en un editor de texto y vuelve a esta ventana."
        )
        questions = [
            ("rgb", "RGB", ["apagado", "fijo", "efecto en movimiento", "otro", "sin comprobar"]),
            ("oled", "OLED", ["muestra contenido", "apagada o en blanco", "otro", "sin comprobar"]),
            (
                "keys",
                "Respuesta al pulsar una tecla",
                ["responde", "sin respuesta", "sin comprobar"],
            ),
        ]
        for key, question, options in questions:
            typer.echo(f"\n{question}")
            readings[key] = {
                "value": choose("Opción", options),
                "source": "operador",
                "timestamp": timestamp(),
            }
            self.save()


SIDE_LABELS = {Side.right: "derecha", Side.left: "izquierda"}


def run_guide(parent: Path, *, only_side: Side | None = None) -> None:
    session = GuidedSession(parent)
    typer.echo(f"Sofle Diagnostics · Guía del ZoneKeyboards blanco\nRegistro: {session.path}")
    typer.echo("Cada paso se guarda al terminar. Puedes detener la guía con Ctrl+C.")
    typer.echo(
        "Para responder puedes usar el teclado del equipo o el teclado en pantalla del sistema."
    )
    if only_side is not None:
        label = SIDE_LABELS[only_side]
        typer.echo(
            f"Primero tomaremos una referencia sin el ZK y luego conectaremos solo la mitad {label}."
        )
    else:
        typer.echo("Empieza con el USB conectado a la derecha del ZK blanco.")
    try:
        session.record["usb_location"] = typer.prompt(
            "Etiqueta del puerto USB", default="sin identificar"
        )
        session.save()
        initial = None
        if only_side is None:
            typer.echo(
                "\n1. Conexión actual. Deja el USB en la derecha del ZK blanco. Deja el TRS tal como está."
            )
            cable = choose("Estado actual del TRS", ["conectado", "desconectado", "desconocido"])
            typer.echo(
                "Esperamos que el sistema enumere la mitad conectada. Comprueba si el efecto derecho se mueve."
            )
            current, initial = session.capture(
                "derecha inicial", "right", cable, "El ZK aparece como dispositivo HID."
            )
            session.observe(current, "derecha")
            if cable == "conectado":
                session.observe(current, "izquierda")

        baseline_number = 1 if only_side is not None else 2
        typer.echo(
            f"\n{baseline_number}. Inventario sin el ZoneKeyboards. Esperamos que desaparezcan sus colecciones HID."
        )
        typer.echo(
            "Si el Sofle es tu único teclado, abre ahora el teclado en pantalla del sistema. Podrás hacer clic en Intro con el ratón."
        )
        typer.echo(
            "Retira primero el USB. Con ambas mitades sin alimentación, separa el TRS y deja el teclado desconectado."
        )
        input(
            "Pulsa Enter con otro teclado o con el teclado en pantalla cuando el ZK esté desconectado: "
        )
        offline, baseline = session.capture(
            "sin teclado",
            None,
            "desconectado",
            "Las colecciones del ZK desaparecen. Los demás HID pueden seguir visibles.",
        )
        if initial is not None and initial.status == baseline.status == "confirmado":
            disappeared = visible_ids(initial) - visible_ids(baseline)
            offline["ids_removed_since_initial"] = sorted(disappeared)
            session.save()
            typer.echo(f"Colecciones que desaparecieron del inventario: {len(disappeared)}.")
            if not disappeared:
                typer.echo(
                    "La desconexión queda por verificar. Este inventario no permite atribuir filas al ZK."
                )

        sides = [only_side] if only_side is not None else list(SIDE_LABELS)
        for number, side in enumerate(sides, start=baseline_number + 1):
            label = SIDE_LABELS[side]
            typer.echo(f"\n{number}. Mitad {label} aislada.")
            if side == Side.left and only_side is None:
                typer.echo("Desconecta el USB de la derecha antes de moverlo a la izquierda.")
            typer.echo(
                f"Con el TRS separado, conecta solo la {label} al mismo cable y puerto USB. Espera unos segundos a que el sistema la enumere."
            )
            typer.echo(
                "Esperamos ver sus colecciones HID. Observa teclas, OLED y RGB. Si el RGB está apagado, regístralo igualmente."
            )
            input("Pulsa Enter cuando hayas terminado de conectar: ")
            step, report = session.capture(
                f"{label} aislada",
                side,
                "desconectado",
                "La mitad conectada aparece en el inventario HID.",
            )
            if baseline.status == report.status == "confirmado":
                appeared = sorted(visible_ids(report) - visible_ids(baseline))
                step["ids_added_since_baseline"] = appeared
                session.save()
                typer.echo(
                    f"ID visibles que se agregaron respecto al paso {baseline_number}: "
                    + (", ".join(appeared) or "ninguno")
                )
            session.observe(step, label)
    except (KeyboardInterrupt, EOFError, typer.Abort):
        session.record["state"] = "interrumpida"
        session.save()
        typer.echo(f"Sesión interrumpida. Datos guardados en {session.path}", err=True)
        raise typer.Exit(1) from None

    session.record["state"] = "finalizada"
    session.record["finished_at"] = timestamp()
    session.save()
    typer.echo(f"\nGuía finalizada. Informe: {session.path}")
    typer.echo(
        "Para volver a unir las mitades, retira primero el USB, conecta el TRS y vuelve a conectar el USB."
    )


def visible_ids(report: DiscoveryReport) -> set[str]:
    return {item.device_id for item in report.collections if item.device_id}
