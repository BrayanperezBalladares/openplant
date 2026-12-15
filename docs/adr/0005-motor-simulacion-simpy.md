# ADR 0005: Motor de simulación con SimPy, avanzado desde asyncio

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim

## Contexto

El motor modela celdas en serie con buffers, tiempos de ciclo aleatorios, scrap, averías que
interrumpen la pieza en curso, microparos y fallas inyectables. Tiene tres requisitos que mandan:

1. **Determinismo:** misma semilla, mismo flujo de mensajes (métrica M3 del spec 01).
2. **Velocidad configurable:** `speed: 1` es tiempo real, `speed: N` es N veces más rápido y
   `speed: 0` es máxima velocidad. Un turno de 8 h a `speed: 0` tiene que terminar en menos de 60 s.
3. **Convivir con asyncio**, donde corren MQTT y OPC UA.

## Decisión

Usar **SimPy** con un `simpy.Environment` normal (no el `RealtimeEnvironment`), avanzado paso a paso
desde una tarea de asyncio:

```python
# ponytail: pacing loop; replace with a smarter scheduler only if CA12 fails
while running:
    target = env.now + tick_s
    while env.peek() <= target:
        env.step()
    # speed 0 = as fast as possible, but still yield so MQTT and OPC UA can run
    await asyncio.sleep(tick_s / speed if speed > 0 else 0)
```

- Cada celda es un proceso SimPy. Las averías usan `process.interrupt()`, como en el ejemplo
  "machine shop" de la documentación de SimPy.
- Los buffers entre celdas son `simpy.Store(capacity=N)`.
- Cada celda tiene su propio `random.Random`, sembrado con la semilla del escenario y el id de la
  celda. Las fallas inyectadas usan otro generador, así no desplazan la secuencia aleatoria de las
  celdas.
- El motor no hace I/O: emite eventos a una cola acotada, y los publicadores los consumen. Si la
  cola se llena (consumidor lento o broker caído), el motor espera: contrapresión en vez de
  descartar. Eso hace posible `speed: 0` sin perder mensajes.
- El motor asigna el `seq` de cada mensaje (uno por celda, desde 0) y su `ts` (`start_time` +
  `env.now`), así ambos son deterministas.

Fuente: documentación de SimPy en Context7 (`/websites/simpy_readthedocs_io_en`).

## Alternativas consideradas

**Máquina de estados propia en asyncio puro.** No suma dependencias y comparte el loop sin más. Pero
`asyncio.sleep` mide tiempo real, así que el tiempo acelerado exige un reloj virtual propio. El
orden de las tareas depende del sistema operativo, lo que rompe el determinismo. Además, la
semántica de interrumpir una pieza y retomarla habría que escribirla a mano. Es reinventar SimPy.
Descartado.

**`simpy.rt.RealtimeEnvironment` en un hilo aparte.** Trae el `factor` de tiempo listo. Pero su
`run()` bloquea, exige un puente entre hilos hacia asyncio, y con `strict=True` lanza error si el
cómputo se atrasa. Avanzar el `Environment` desde asyncio da el mismo resultado sin hilos. Descartado.

**Salabim u otros motores de eventos discretos.** Menos conocidos y con más API de la que hace falta.
Descartado.

## Consecuencias

- El motor se prueba sin red y sin reloj real: se avanza `env.run(until=...)` y se comparan eventos.
- Si el loop de asyncio se atrasa (por ejemplo por OPC UA), el tiempo simulado se atrasa respecto
  al real, pero los datos siguen siendo correctos y deterministas. La desviación se mide en CA12.
- Los comandos que llegan por MQTT entran al motor como fallas con marca de tiempo simulada y se
  registran. Repetir una corrida con comandos exige reproducir ese registro.
- A `speed: 0` el límite real es el publicador MQTT, no SimPy. Lo mide M5 del spec 01.

## Versión y mantenimiento (verificado el 2026-12-15)

- Versión vigente en PyPI: **4.1.2**, publicada el 2026-05-24. Se fija como `simpy>=4.1.2,<5`.
- PyPI la declara "Production/Stable" y lista Python 3.10 a 3.14 (`requires_python >=3.8`), así que
  3.12 está soportado.
- El repositorio (`gitlab.com/team-simpy/simpy`) no está archivado; última actividad el 2026-07-14.
  Saca pocas versiones, pero es una librería madura con una API que casi no cambia, así que el ritmo
  bajo no es una señal de abandono.
- Fuentes: `https://pypi.org/pypi/simpy/json` y la API de GitLab del proyecto.
