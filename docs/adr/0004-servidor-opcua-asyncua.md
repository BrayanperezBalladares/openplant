# ADR 0004: Servidor OPC UA con asyncua

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim

## Contexto

En planta, los PLC y SCADA exponen datos por OPC UA, no por MQTT. Para que el simulador sirva para
practicar integración industrial, tiene que ofrecer también un servidor OPC UA con la jerarquía
ISA-95 de la línea. Debe correr en el mismo event loop de asyncio que el resto del simulador.

## Decisión

Usar **asyncua** (FreeOpcUa, `opcua-asyncio`) como servidor OPC UA de **solo lectura**.

- Patrón: `Server()`, `await server.init()`, `set_endpoint(...)`, `register_namespace(...)`,
  objetos anidados con `add_object` y variables con `add_variable`, y `async with server:`.
- NodeIds de tipo string y estables, derivados de la jerarquía ISA-95 (ver spec 01, sección 4.4).
- Los tipos se fijan explícitamente con `ua.VariantType`. Un `int` de Python se convierte en
  `Int64` si no se indica otra cosa.
- Las actualizaciones usan `write_attribute_value`, que hace menos validaciones que `write_value`,
  y se limitan a una tasa máxima (2 Hz por variable) para no frenar el loop.
- Endpoint con política `None` y acceso anónimo.

Fuente: documentación de asyncua en Context7 (`/freeopcua/opcua-asyncio`).

## Alternativas consideradas

**python-opcua (síncrono).** Es la versión anterior de la misma librería, ya en desuso. Obligaría a
usar hilos. Descartado.

**open62541 (C) con bindings.** Es mucho más rápido, pero obliga a compilar C y complica el
Dockerfile. Para el volumen de una línea simulada no hace falta. Descartado.

**Node-RED u otro servidor OPC UA aparte, alimentado por MQTT.** Suma un servicio y un salto más, y
desacopla los valores OPC UA del motor. Descartado.

## Consecuencias

- asyncua es Python puro y de un solo hilo. Con muchas variables a alta velocidad puede atrasar el
  reloj. Se mide en la tarea T7; si no alcanza, se baja la tasa de actualización.
- La escritura y los métodos (por ejemplo inyectar fallas por OPC UA) quedan fuera del MVP.
  `add_method` existe en asyncua, así que agregarlos después no exige cambiar de librería.
- La seguridad (certificados, `Basic256Sha256`, usuarios) queda fuera del MVP. Se agregaría con
  `set_security_policy`, `load_certificate` y `load_private_key`.
- A `speed: 0` las actualizaciones se limitan por tiempo real, no simulado: OPC UA muestra
  instantáneas, no cada evento. El dato completo está en MQTT.

## Versión y mantenimiento (verificado el 2026-12-15)

- Versión vigente en PyPI: **2.2.0**, publicada el 2026-12-06. Se fija como `asyncua>=2.2,<3`.
- Requiere Python ≥ 3.11 y lista 3.11 a 3.15, así que 3.12 está soportado. PyPI la declara "Beta".
- Mantenimiento activo: versiones 2.0 (2026-06-05), 2.0.1 (2026-06-29), 2.1.0 (2026-10-06) y 2.2.0.
  El repositorio `FreeOpcUa/opcua-asyncio` tuvo un push el 2026-12-10, no está archivado y tiene
  193 issues abiertos.
- La serie 2.x es una versión mayor nueva (reconexión automática en el cliente, soporte de PubSub,
  tipado). La documentación que dio Context7 puede ser de 1.x: en T7, contrastar cada llamada con
  la documentación y los ejemplos de 2.2 antes de usarla.
- Fuentes: `https://pypi.org/pypi/asyncua/json` y
  `https://github.com/FreeOpcUa/opcua-asyncio/releases`.
