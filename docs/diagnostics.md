# Investigación del RGB del ZoneKeyboards Sofle RGB ZK blanco

## Punto de partida

El operador comunicó estas observaciones el 1 de diciembre de 2026. La aplicación solo registra metadatos HID. Las observaciones físicas conservan su origen manual.

| Observación comunicada | Alcance de la evidencia |
| --- | --- |
| RGB izquierdo antes estático, ahora apagado. También apagado con USB solo a la izquierda. Teclas y OLED operativos en ambas mitades. RGB derecho operativo en el conjunto. | El síntoma izquierdo se reproduce sin el enlace entre mitades. Falta registrar el comportamiento de la derecha aislada en las mismas condiciones. |
| Errores en la interfaz de iluminación de VIA. | Falta el mensaje exacto, la versión de la aplicación y la definición del teclado cargada. |
| TRS con continuidad en los tres conductores y sin cortos detectados en reposo. | Cubren las condiciones estáticas de la prueba. |
| J1 izquierdo VCC–GND de 16,58 kΩ. VCC–GND de 4,63 V a la izquierda y de 4,50 V a la derecha. | Los puntos de medida son J1. Queda pendiente identificar y medir la alimentación local del primer LED bajo condiciones comparables. |
| Continuidad en J6 y ENA. Lectura inestable en Light Sel. Sin continuidad directa detectada de LED en J1 a los 24 pines del controlador. | Light Sel queda por verificar. El recorrido entre J1 y el controlador depende de la revisión y los componentes intermedios. |

Siguen por verificar la revisión de PCB, el controlador, las versiones de QMK y VIA, el motor RGB, el pin y recorrido de datos, y la alimentación y señal en la entrada del primer LED. El ATmega32U4 es una hipótesis. La guía de ensamblaje sirve para contrastar serigrafías cuando se identifique la revisión. [ZoneKeyboards](https://zonekeyboards.cl/assembly-sofle-rgb) · [Diseño Sofle original](https://github.com/josefadamcik/SofleKeyboard)

## Cambios al plan y criterios de avance

1. **Descubrimiento.** Separar presencia HID, coincidencia de usos Raw HID y compatibilidad VIA. La Fase 1 termina cuando cada colección se puede enumerar, seleccionar explícitamente y exportar sin enviar reportes HID. El ID selecciona una colección local. Para comparar capturas se usarán VID/PID, interfaz y usos junto con el lado declarado. El mismo ID puede reaparecer al cambiar de mitad.
2. **Sesiones físicas comparables.** Mantener puerto, cable USB y estado del TRS. Distinguir lado físico, mitad conectada al USB y rol que le asigna el firmware. Conservar como observaciones distintas la derecha en el conjunto y la derecha aislada. Anotar la respuesta visual en cada topología. QMK admite varias formas de determinar el lado. [Split Keyboard](https://docs.qmk.fm/features/split_keyboard)
3. **VIA.** Antes de una futura lectura, identificar la definición VIA aplicable y su revisión. Registrar por separado versión del esquema de definición, protocolo informado por el dispositivo y versión de firmware si está expuesta. Versionar cada consulta con fuente, compatibilidad, Report ID y longitudes de solicitud y respuesta en el host. Una lectura lógica de VIA requiere transmitir una solicitud. Reservar estados distintos para tiempo agotado, respuesta inválida, comando explícitamente no soportado y dato sin consultar. [Especificación VIA](https://www.caniusevia.com/docs/specification/) · [Cliente oficial](https://github.com/the-via/app) · [QMK 0.28.0, definiciones VIA](https://github.com/qmk/qmk_firmware/blob/0.28.0/quantum/via.h)
4. **Interpretación del RGB.** Distinguir el valor lógico del firmware, el efecto visible y la medición eléctrica. Que la izquierda siga apagada con USB aislado reduce la prioridad de una hipótesis basada exclusivamente en el TRS. El próximo dato físico discriminante es identificar la revisión y el primer LED de su cadena para poder contrastar VCC local y DIN con la derecha. Una respuesta HID carece de información sobre la llegada de la señal a ese punto.
5. **Pruebas activas futuras.** Documentar el motor y el manejador concreto de cada comando antes de evaluar escrituras. RGB Lighting admite sincronización configurada para un teclado dividido. RGB Matrix tiene sus propias funciones y opciones de persistencia. El respaldo JSON de VIA cubre datos exportables por el cliente. El firmware y el contenido completo de EEPROM requieren evidencia independiente. Una eventual restauración requiere valores originales legibles y compatibilidad comprobada. [RGB Lighting](https://docs.qmk.fm/features/rgblight) · [RGB Matrix](https://docs.qmk.fm/features/rgb_matrix)

## Referencias de implementación

Consulta documental del 2 de diciembre de 2026. Las revisiones citadas identifican código de referencia. La versión instalada en cada mitad del ZoneKeyboards sigue por verificar.

- El binding Python `hidapi` 0.15.0 implementa `hid.enumerate()` y devuelve diccionarios con la ruta opaca, VID/PID y metadatos de cada entrada. Los textos ausentes pueden llegar vacíos. [Implementación 0.15.0](https://github.com/trezor/cython-hidapi/blob/0.15.0/hid.pyx) · [Distribución Python](https://pypi.org/project/hidapi/0.15.0/)
- HIDAPI define la ruta por plataforma, el bus y el valor centinela para interfaz desconocida. Los campos de uso dependen del backend. [Cabecera HIDAPI 0.15.0](https://github.com/libusb/hidapi/blob/hidapi-0.15.0/hidapi/hidapi.h) · [Referencia de la estructura](https://libusb.info/hidapi/structhid__device__info.html)
- La documentación en línea de QMK describe la pareja configurable 0xFF60 y 0x61. Esta es la única heurística de protocolo que aplica la herramienta en esta fase. [Raw HID](https://docs.qmk.fm/features/rawhid)
