"""Prepara las dependencias por usuario y ejecuta la misma CLI que el paquete."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def prepare(root: Path) -> Path:
    target = root / "packages"
    if target.is_dir():
        return target

    print(
        "Primera ejecución. Preparando los componentes de Sofle Diagnostics desde PyPI…",
        file=sys.stderr,
        flush=True,
    )
    with TemporaryDirectory(dir=root, prefix=".install-") as work:
        staged = Path(work) / "packages"
        (wheel,) = root.glob("sofle_diagnostics-*.whl")
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-X",
                "utf8",
                "-m",
                "pip",
                "--isolated",
                "--disable-pip-version-check",
                "--no-input",
                "install",
                "--index-url",
                "https://pypi.org/simple",
                "--only-binary=:all:",
                "--no-compile",
                "--no-warn-script-location",
                "--target",
                str(staged),
                str(wheel),
            ],
            stdout=sys.stderr,
            check=True,
        )
        try:
            staged.rename(target)
        except OSError:
            if not target.is_dir():
                raise
    return target


def main() -> int:
    try:
        packages = prepare(Path(__file__).resolve().parent)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(
            f"No se pudo preparar la aplicación ({exc}). "
            "Verifica el acceso a PyPI y el espacio disponible y vuelve a abrir el ejecutable.",
            file=sys.stderr,
        )
        return 1

    sys.path.insert(0, os.fspath(packages))
    from sofle_diagnostics.cli import app

    name = "sofle.exe" if os.name == "nt" else "sofle-linux-x86_64"
    if len(sys.argv) == 1:
        app(args=["guia"], prog_name=name)
    else:
        app(prog_name=name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
