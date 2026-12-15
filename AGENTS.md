# OpenPlant — reglas para agentes (Claude Code y Codex)

Este archivo lo leen los dos agentes. CLAUDE.md lo importa. No dupliques estas reglas en otro lado.

## Qué es este repositorio
Monorepo con 10 proyectos open source de datos e IA para manufactura. Cada proyecto vive en
`projects/NN-nombre/`, funciona solo y alimenta al siguiente. El objetivo es que un desconocido
lo levante con un comando y que todo se construya en público.

| # | Carpeta | Proyecto |
|---|---|---|
| 1 | projects/01-openplant-sim | Simulador de planta (MQTT + OPC UA) |
| 2 | projects/02-iiot-ingest | Sensor → Redpanda → TimescaleDB → Grafana |
| 3 | projects/03-oee-warehouse | Modelo dimensional con dbt + Dagster |
| 4 | projects/04-plant-data-contracts | Validador de contratos de datos (CLI + librería) |
| 5 | projects/05-predictive-maintenance | Mantenimiento predictivo como servicio |
| 6 | projects/06-edge-visual-inspection | Detección de defectos en el borde (ONNX) |
| 7 | projects/07-form-digitizer | OCR + LLM para bitácoras de planta |
| 8 | projects/08-supervisor-copilot | Agente RAG + text-to-SQL con evaluaciones |
| 9 | projects/09-factory-data-platform | Arquitectura de referencia (UNS, ISA-95, k3s) |
| 10 | projects/10-ai-assurance | Trazas, drift, auditoría y aprobación humana |

## Flujo de trabajo obligatorio
1. **Spec antes de código.** Ningún proyecto se implementa sin `docs/specs/NN-*.md` aprobado por Brayan.
2. **Decisiones en ADR.** Toda decisión de tecnología o diseño va en `docs/adr/NNNN-titulo.md`
   (formato: Contexto, Decisión, Alternativas, Consecuencias).
3. **Test primero** cuando el comportamiento es verificable. Ningún PR sin pruebas que pasen.
4. **Cambios pequeños.** Una rama por tarea, con máximo ~400 líneas cambiadas, que se fusiona en la
   rama de integración del proyecto (`feat/NN-nombre`) cuando pasa su verificación. Un PR por
   proyecto, de la rama de integración hacia `main`.
5. **Revisión cruzada.** Lo que construye Claude lo revisa Codex, y al revés. Nunca se autoaprueba.
6. **Alcance quirúrgico.** Cambia solo lo que la tarea pide. No refactorices "de paso".

## Estándares técnicos
- Python 3.12, gestión con `uv`. Formato y lint con `ruff`, tipos con `mypy --strict` en código nuevo.
- Pruebas con `pytest`. Cobertura mínima 80% en lógica de negocio.
- Todo proyecto arranca con `docker compose up` desde su carpeta y trae datos de ejemplo.
- Configuración por variables de entorno. Nunca secretos en el repo; usar `.env.example`.
- Datos: solo simulados o datasets públicos con licencia citada. Nunca datos de un empleador.
- Cada proyecto tiene: README (problema, demo, inicio rápido, arquitectura, limitaciones),
  `Makefile` con `make up`, `make test`, `make lint`, y licencia MIT.
- Los `Makefile` solo llaman comandos multiplataforma: `uv run ...`, `docker compose ...`,
  `python ...`. Nada de sintaxis específica de bash (`if [ ]`, `$$(...)`, cadenas largas de `&&`,
  `rm -rf`, `export`) ni de cmd. Deben funcionar igual en Windows y en el CI de Ubuntu.
- Si una tarea necesita lógica (limpiar carpetas, esperar a un servicio, medir), va en un script
  Python en `tools/` o `scripts/` del proyecto y el `Makefile` solo lo llama.

## Definición de terminado (DoD)
- [ ] `make lint` y `make test` pasan en local y en CI.
- [ ] El README permite levantarlo desde cero sin preguntar nada.
- [ ] La métrica de éxito del spec está medida y escrita en el README.
- [ ] ADRs creados para cada decisión nueva.
- [ ] Entrada en `docs/devlog.md` (qué se hizo, qué falló, qué se aprendió).

## Delegación y modelos
- El orquestador (modelo de primer nivel) planifica, decide arquitectura, divide tareas y verifica.
- Trabajo mecánico y voluminoso (boilerplate, docker-compose, fixtures, datos de prueba,
  docstrings, README a partir de código) se delega a agentes de modelo barato.
- Implementación normal se delega a un modelo intermedio.
- La verificación final la hace un modelo fuerte que no escribió el código.
- Delega solo si puedes nombrar la razón: explorar, escribir en paralelo, proteger el contexto
  o verificar de forma independiente. Si no, hazlo directo.

## Prohibido
- Ejecutar comandos destructivos (`rm -rf`, `git push --force`, borrar ramas remotas) sin pedirlo.
- Inventar APIs de librerías: consulta la documentación (Context7) antes de usar una API.
- Marcar una tarea como terminada si las pruebas no pasan.
