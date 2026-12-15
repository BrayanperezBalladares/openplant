# ADR 0002: Cliente MQTT con aiomqtt 2.x

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim (aplica a cualquier proyecto que publique o consuma MQTT)

## Contexto

El simulador corre sobre asyncio: el reloj, el servidor OPC UA y el publicador MQTT comparten un
mismo event loop. El cliente MQTT tiene que publicar con QoS 1, mensajes retenidos y Last Will,
suscribirse a un topic de comandos y reconectar si el broker se reinicia (CA8 del spec 01).

## Decisión

Usar **aiomqtt**, fijado a `>=2,<3`.

- Se usa con `async with aiomqtt.Client(...)` y `await client.publish(...)`, dentro del mismo loop
  que el resto del simulador.
- La v2 no reconecta sola. El publicador envuelve el cliente en un bucle que captura `MqttError`,
  espera con backoff exponencial (1, 2, 4, 8, 16 y luego 30 s como tope) y vuelve a entrar. Al
  reconectar, la espera vuelve a 1 s.
- Una caída del broker no pierde el estado de la simulación: el motor sigue corriendo, los mensajes
  esperan en la cola acotada del bus y se publican en orden al reconectar, sin huecos de `seq`. Si
  la cola se llena, el motor espera (ADR 0005). Esto se prueba en CA8 con una prueba de integración
  que detiene y arranca un Mosquitto real.
- El Last Will se configura con `will=aiomqtt.Will(...)`.
- En Windows, el punto de entrada fija `asyncio.WindowsSelectorEventLoopPolicy()`, porque aiomqtt v2
  se apoya en paho y necesita `add_reader`/`add_writer`, que el `ProactorEventLoop` no tiene. En el
  contenedor Linux no hace falta.

Fuente: documentación de aiomqtt y paho-mqtt consultada con Context7 (`/empicano/aiomqtt`,
`/eclipse-paho/paho.mqtt.python`).

## Alternativas consideradas

**paho-mqtt 2.x directo.** Es la librería de referencia y trae reconexión automática. Pero se basa
en hilos (`loop_start()`): hay que puentear cada callback al loop de asyncio con
`call_soon_threadsafe`. Es más código y más fácil equivocarse. Descartado.

**aiomqtt 3.x.** Es asyncio puro, sin paho, con reconexión incluida. Pero está en alfa
(`3.0.0-alpha.1`) y solo soporta MQTT v5. No se apoya un proyecto público en una alfa. Se
reconsidera cuando salga estable.

**gmqtt / asyncio-mqtt.** gmqtt tiene menos uso y menos mantenimiento. asyncio-mqtt es el nombre
anterior de aiomqtt. Descartados.

## Consecuencias

- El bucle de reconexión es código propio. Se cubre con una prueba de reinicio del broker.
- Migrar a aiomqtt v3 cambia la API (`client.messages()`, `QoS` enum, reconexión). Será un PR
  aparte con su propio ADR.
- Quien corra el simulador fuera de Docker en Windows depende de la política del loop. Queda
  documentado en el README.
