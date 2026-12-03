# Sofle Diagnostics

La versión 0.1 inventaría las colecciones que HIDAPI hace visibles al sistema operativo. El objetivo inicial es identificar las que aparecen al conectar por separado cada mitad del **ZoneKeyboards Sofle RGB ZK blanco**. La aplicación solo llama a `hid.enumerate()`. Las pruebas automatizadas usan un backend simulado.

## Ejecutable para Windows 11 x64

Abre `dist/sofle.exe` con doble clic para iniciar la guía. Empieza con el USB conectado a la derecha y sigue los avisos antes de mover cables. El programa indica lo esperado y te pide registrar el estado visible de RGB, OLED y teclas. Guarda cada respuesta y cada inventario en `%USERPROFILE%\SofleDiagnostics\informes\sesion-…\sesion.json`. Si detienes la guía, las respuestas ya guardadas siguen disponibles. La primera ejecución requiere conexión a PyPI para instalar las dependencias en la caché de tu usuario. El ejecutable trae Python y la aplicación. Las siguientes ejecuciones de esa misma compilación reutilizan los componentes guardados en `%LOCALAPPDATA%\SofleDiagnostics`. Para guardar un informe, copia el ejecutable a una carpeta de Windows con permiso de escritura y abre PowerShell en esa carpeta.

```powershell
.\sofle.exe guia
.\sofle.exe scan --output inventario-actual.json
.\sofle.exe inspect --help
```

El procedimiento manual siguiente también está disponible para capturas individuales. Sustituye `$sofle` por `.\sofle.exe` en los ejemplos si usas el ejecutable.

## Ejecutable para Linux x86-64

Copia `dist/sofle-linux-x86_64` al equipo Linux que tenga el teclado conectado. El ejecutable incluye CPython y usa la caché del usuario (`$XDG_CACHE_HOME/SofleDiagnostics` o `~/.cache/SofleDiagnostics`). La primera ejecución descarga dependencias desde PyPI. Está dirigido a distribuciones x86-64 con glibc. Para la prueba física, ejecuta la guía en el sistema al que está conectado el USB.

```bash
chmod +x ./sofle-linux-x86_64
./sofle-linux-x86_64 guia --solo-izquierda
```

En Windows, la prueba de la izquierda se inicia con `.\sofle.exe guia --solo-izquierda`. Para registrar la derecha aislada, usa `guia --solo-derecha` en cualquiera de los dos ejecutables. La guía abre una sesión en la carpeta `SofleDiagnostics/informes` de tu usuario. Primero registra los HID visibles con el ZK desconectado. Después pide conectar solo la mitad elegida y guarda los ID que aparecieron y las observaciones de RGB, OLED y teclas. Conecta y desconecta el TRS siempre con ambas mitades sin alimentación USB. Si la enumeración falla o el lado aislado no escribe, puedes contestar desde otro teclado o con el teclado en pantalla.

En Linux, el transporte prefiere el backend hidraw del paquete hidapi cuando está disponible, para leer los usos HID publicados por el sistema. [Implementación Linux del binding](https://github.com/trezor/cython-hidapi/blob/0.15.0/setup.py) · [Campos de HIDAPI](https://libusb.info/hidapi/structhid__device__info.html)

## Instalación desde el código en Windows 11

Desde PowerShell nativo, en la carpeta que contiene `pyproject.toml`, con Python 3.12 instalado, ejecuta lo siguiente. Para otra versión compatible, ajusta el selector de `py`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\sofle.exe --help
```

La instalación usa el paquete de Python `hidapi`, que expone el módulo `hid`. Se puede invocar el ejecutable directamente sin activar el entorno ni cambiar permisos o controladores.

## Capturar una referencia reproducible

1. Desconecta el USB de ambas mitades antes de cambiar el TRS. Deja el TRS desconectado y el Futumaster aparte. La guía de ZoneKeyboards describe el riesgo de cortocircuito al manipular el enlace con alimentación. [Guía de montaje](https://zonekeyboards.cl/assembly-sofle-rgb)
2. Ejecuta el inventario con el ZoneKeyboards desconectado. Conecta únicamente la derecha y repite el inventario. Las filas nuevas permiten asociar las colecciones con la mitad que acabas de conectar. Una mitad puede añadir varias filas.
3. Copia el ID completo de la colección de interés. Si hay una candidata Raw HID, empieza por ella. Guarda la captura con el lado y las condiciones declaradas. Anota aparte si el RGB derecho funciona también **en esta topología aislada**.
4. Desconecta el USB derecho, conecta únicamente la izquierda con el mismo cable y puerto y repite el procedimiento. Vuelve a identificar la colección aunque Windows reutilice el ID. Conserva también el inventario completo si las colecciones difieren.

```powershell
$sofle = ".\.venv\Scripts\sofle.exe"
& $sofle scan
& $sofle scan --json
New-Item -ItemType Directory -Force reports | Out-Null
& $sofle scan --output reports\inventario-derecha.json
& $sofle inspect --device ID_COPIADO --side right --trs desconectado --usb-location "Puerto A" --output reports\derecha.json
# Tras cambiar de mitad y repetir scan, usa el ID visible para la izquierda.
& $sofle inspect --device ID_ACTUAL --side left --trs desconectado --usb-location "Puerto A" --output reports\izquierda.json
```

Los identificadores del ejemplo son marcadores de posición. El puerto es una etiqueta del operador. `--side` también declara que la colección elegida pertenece al ZK blanco. Si omites la opción, modelo y lado quedan vacíos. `--output` crea un archivo JSON UTF-8 con un nombre nuevo. Usa nombres diferentes para repetir la captura. `--json` permite integrar la salida estándar con otras herramientas.

## Interpretar el inventario

- `scan` incluye todos los HID visibles, también los de otros periféricos. `inspect` vuelve a enumerar y exige una sola coincidencia exacta. Los ID dependen de la ruta del sistema y los descriptores. Su vigencia depende de la conexión y el equipo.
- `raw_hid_hint` indica **candidata** si coinciden los dos usos predeterminados de QMK, **otra colección** si los valores conocidos difieren e **indeterminado** si falta alguno. Un firmware puede personalizar ambos usos. [QMK Raw HID](https://docs.qmk.fm/features/rawhid)
- El JSON incluye versión del esquema, hora UTC, sistema anfitrión, operación, contexto declarado, resultado, estado, siguiente paso y cambios. Los enteros HID están en decimal en JSON. Por ejemplo, 65376 y 97 corresponden a 0xFF60 y 0x61. Un valor `null` indica un dato no disponible. En `bus_type`, 0 indica desconocido y 1 indica USB. [Campos de HIDAPI](https://libusb.info/hidapi/structhid__device__info.html)
- `confirmado` califica únicamente el resultado de la enumeración. Una lista vacía significa cero colecciones visibles. HIDAPI puede omitir interfaces inaccesibles y devolver una lista vacía sin detallar el motivo. Revisa el cable USB y el inventario de Windows si falta la mitad esperada.
- Los errores de enumeración comunicados por el sistema, de selección y de archivo devuelven código 1. Los errores de uso devuelven 2. Los informes contienen rutas locales y pueden contener series de periféricos. Para compartir una captura de la mitad, `inspect` permite exportar solo la colección elegida.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

El transporte se limita a enumerar. El diagnóstico interpreta los metadatos y la presentación produce tabla o JSON. Las capas VIA y RGB se incorporarán en su fase autorizada. Las observaciones del teclado, los criterios para las fases siguientes y las fuentes están en [las notas de diagnóstico](docs/diagnostics.md).


## Empaquetar el ejecutable

Desde la raíz del proyecto, el constructor utiliza Go, Python con setuptools y wheel, una distribución embebible de CPython para Windows x64 descomprimida y la rueda universal de pip. El destino es `dist/sofle.exe`. El lanzador extrae el runtime en la caché de Windows. Python ejecuta la misma CLI que la instalación desde el código. [Distribución embebible de CPython](https://docs.python.org/3/using/windows.html#the-embeddable-package)

```powershell
py packaging/windows/build.py RUTA_DEL_RUNTIME RUTA_DE_LA_RUEDA_PIP
```

Para Linux, pasa al constructor la carpeta de una distribución redistribuible de CPython x86-64 con glibc y pip. Para esta compilación se utilizó Python 3.14.7.

```bash
python3 packaging/linux/build.py /ruta/a/cpython-linux-x86_64
```
