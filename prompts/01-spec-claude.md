# 01 — Spec del proyecto (Claude Code, orquestador en opus)

Uno por proyecto. Cambia `NN` y el nombre. Este paso NO escribe código.

```text
Vamos a especificar el proyecto NN (<nombre según AGENTS.md>). Lee AGENTS.md, los specs y ADRs existentes y el código de los proyectos anteriores de los que este depende.

Fase 1 — Investigación (delega la exploración, no la escritura):
- Lanza exploradores en paralelo para: (a) revisar qué expone el código de los proyectos previos que este proyecto va a consumir; (b) consultar con Context7 la documentación actual de las librerías candidatas.
- Tráeme un resumen de 10 líneas máximo con lo que encontraron.

Fase 2 — Escribe docs/specs/NN-<nombre>.md con estas secciones:
1. Problema y usuario concreto (una persona real: rol, situación, dolor).
2. Alcance del MVP y lo que queda fuera explícitamente.
3. Arquitectura: diagrama Mermaid de componentes y flujo de datos.
4. Interfaces: contratos de entrada/salida (topics MQTT, esquemas, endpoints, tablas).
5. Métrica de éxito medible y cómo se mide.
6. Criterios de aceptación en formato verificable (Dado / Cuando / Entonces).
7. Plan de tareas: lista numerada de 5 a 12 tareas, cada una de un PR pequeño, con dependencias y el modelo sugerido (haiku = mecánica, sonnet = implementación, opus = diseño o riesgo).
8. Riesgos y preguntas abiertas.

Fase 3 — Por cada decisión de tecnología, crea un ADR en docs/adr/.

Detente al terminar y pídeme aprobación. No implementes nada hasta que diga "aprobado".
```
