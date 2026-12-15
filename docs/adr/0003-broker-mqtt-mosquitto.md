# ADR 0003: Broker MQTT Eclipse Mosquitto 2

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim (los proyectos 02 en adelante reutilizan el mismo broker)

## Contexto

El simulador necesita un broker MQTT que arranque con `docker compose up`, sin cuentas ni pasos
manuales, liviano para una laptop, y que soporte mensajes retenidos, Last Will y QoS 1.

## Decisión

Usar la imagen oficial **`eclipse-mosquitto:2`** con este `mosquitto.conf` mínimo, montado en
`/mosquitto/config/mosquitto.conf`:

```text
listener 1883
allow_anonymous true
```

- Mosquitto 2 solo escucha en loopback si no se declara un `listener`, así que la línea es
  obligatoria para que otros contenedores se conecten.
- El compose publica el puerto como `127.0.0.1:1883:1883`, para que no quede expuesto en la red.
- Healthcheck con `mosquitto_sub -h localhost -t '$SYS/#' -C 1 -W 3`. El simulador declara
  `depends_on: { mosquitto: { condition: service_healthy } }`.
- Sin persistencia en el MVP: los datos que importan son los retenidos, y el simulador los vuelve a
  publicar al arrancar.

Fuente: documentación de Mosquitto en Context7 (`/eclipse-mosquitto/mosquitto`), README de la imagen
Docker.

## Alternativas consideradas

**EMQX.** Tiene dashboard, clustering y reglas. Usa bastante más memoria y su configuración es más
pesada. Sobra para una demo local. Descartado para el MVP; el proyecto 09 (arquitectura de
referencia) puede evaluarlo.

**HiveMQ CE.** Corre sobre Java, así que el arranque y la memoria son mayores. Descartado.

**Redpanda o Kafka como entrada directa.** No hablan MQTT, y los dispositivos de planta sí. Kafka
entra en el proyecto 02, detrás del broker.

## Consecuencias

- Acceso anónimo y sin TLS: aceptable solo en local. El README lo advierte y el puerto queda atado
  a `127.0.0.1`.
- Si un proyecto necesita autenticación o TLS, se agrega con un ADR nuevo.
