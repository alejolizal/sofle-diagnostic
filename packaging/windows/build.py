"""Genera dist/sofle.exe a partir de CPython embebible x64 y una rueda de pip."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent


def build(runtime: Path, pip_wheel: Path) -> Path:
    # Se incluyen únicamente los componentes del redistribuible de CPython.
    (standard_library,) = runtime.glob("python3[0-9][0-9].zip")
    stem = standard_library.stem
    runtime_files = [
        standard_library,
        runtime / f"{stem}.dll",
        runtime / "python.exe",
        runtime / "python3.dll",
        runtime / "LICENSE.txt",
        *sorted(runtime.glob("*.pyd")),
        *(
            runtime / name
            for name in (
                "vcruntime140.dll",
                "vcruntime140_1.dll",
                "libcrypto-3.dll",
                "libssl-3.dll",
                "libffi-8.dll",
                "sqlite3.dll",
            )
        ),
    ]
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
        (app_wheel,) = work.glob("sofle_diagnostics-*.whl")
        with ZipFile(work / "payload.zip", "w", compression=ZIP_DEFLATED) as bundle:
            for path in [*runtime_files, app_wheel, HERE.parent / "start.py"]:
                bundle.write(path, path.name)
            bundle.write(pip_wheel, "pip.whl")
            bundle.writestr(f"{stem}._pth", f"{stem}.zip\n.\npip.whl\n")
        shutil.copy(HERE.parent / "launcher.go", work)
        output = PROJECT / "dist" / "sofle.exe"
        output.parent.mkdir(exist_ok=True)
        subprocess.run(
            ["go", "build", "-trimpath", "-ldflags=-s -w", "-o", "sofle.exe", "launcher.go"],
            env={**os.environ, "GOOS": "windows", "GOARCH": "amd64", "CGO_ENABLED": "0"},
            cwd=work,
            check=True,
        )
        shutil.copyfile(work / "sofle.exe", output)
        output.chmod(0o755)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "runtime", type=Path, help="Directorio del CPython embebible de Windows x64"
    )
    parser.add_argument("pip_wheel", type=Path, help="Rueda universal de pip")
    options = parser.parse_args()
    print(build(options.runtime, options.pip_wheel))
