"""Empaqueta CPython redistribuible para Linux x86-64 con glibc y la CLI."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

PACKAGING = Path(__file__).resolve().parents[1]
PROJECT = PACKAGING.parent


def build(runtime: Path) -> Path:
    runtime = runtime.resolve()
    interpreter = runtime / "bin/python3"
    # La distribución redistribuible resuelve su biblioteca estándar al reubicarse.
    library = Path(
        subprocess.check_output(
            [str(interpreter), "-I", "-c", "import sysconfig; print(sysconfig.get_path('stdlib'))"],
            text=True,
        ).strip()
    )
    library.relative_to(runtime)
    if not (library / "site-packages/pip/__main__.py").is_file():
        raise ValueError("La distribución de CPython debe incluir pip.")
    output = PROJECT / "dist/sofle-linux-x86_64"
    with TemporaryDirectory() as temp:
        work = Path(temp)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-deps",
                "--no-build-isolation",
                "--wheel-dir",
                str(work),
                str(PROJECT),
            ],
            check=True,
        )
        (wheel,) = work.glob("sofle_diagnostics-*.whl")
        with ZipFile(work / "payload.zip", "w", compression=ZIP_DEFLATED) as bundle:
            bundle.write(interpreter, "bin/python3")
            for path in sorted((runtime / "lib").glob("*.so*")):
                if path.is_file() and not path.is_symlink():
                    bundle.write(path, path.relative_to(runtime))
            for path in sorted(library.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    bundle.write(path, path.relative_to(runtime))
            for path in [PACKAGING / "start.py", wheel]:
                bundle.write(path, path.name)
        shutil.copy(PACKAGING / "launcher.go", work)
        subprocess.run(
            ["go", "build", "-trimpath", "-ldflags=-s -w", "-o", "sofle", "launcher.go"],
            env={**os.environ, "GOOS": "linux", "GOARCH": "amd64", "CGO_ENABLED": "0"},
            cwd=work,
            check=True,
        )
        output.parent.mkdir(exist_ok=True)
        shutil.copyfile(work / "sofle", output)
        output.chmod(0o755)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "runtime", type=Path, help="Distribución relocatable de CPython para Linux x86-64 con pip"
    )
    print(build(parser.parse_args().runtime))
