# ADR 0001: Monorepo y stack base

- Estado: aceptada
- Fecha: 2026-12-15

## Contexto

OpenPlant son 10 proyectos open source de datos e IA para manufactura. Cada proyecto funciona solo
y alimenta al siguiente (el simulador produce datos para la ingesta, la ingesta alimenta el
warehouse, y así sucesivamente). Además, el objetivo es que un desconocido levante cualquier
proyecto con un solo comando y que todo se construya en público.

Eso exige: un lugar único para compartir reglas, specs, ADRs y CI; un stack de Python uniforme para
que un lector no tenga que aprender herramientas nuevas en cada proyecto; y un arranque reproducible
con `docker compose up`.

## Decisión

1. **Monorepo** en un solo repositorio git. Cada proyecto vive en `projects/NN-nombre/` con su
   propio `README.md`, `Makefile` (`make up`, `make test`, `make lint`), dependencias y licencia MIT.
2. **Python 3.12** como versión única del lenguaje, gestionada con **uv** (versión de Python,
   entorno virtual y lockfile).
3. **ruff** para formato y lint. **mypy --strict** en código nuevo (ya definido en AGENTS.md).
4. **pytest** para pruebas, con cobertura mínima de 80% en lógica de negocio.
5. **Docker Compose** como forma estándar de levantar cada proyecto desde su carpeta, con datos de
   ejemplo incluidos.
6. **Licencia MIT**, en la raíz y en cada proyecto.
7. **CI con GitHub Actions**: por cada carpeta de `projects/` que tenga `Makefile`, se ejecutan
   `make lint` y `make test`. Mientras no exista ningún Makefile, el CI pasa sin ejecutar nada.

## Alternativas consideradas

**Repositorio por proyecto (polyrepo).** Aísla versiones y permisos, pero multiplica CI, licencias,
ADRs y enlaces entre proyectos. Como los proyectos se encadenan, un cambio en el contrato de datos
tendría que coordinarse en varios repos. Descartado.

**Gestión de dependencias con Poetry, pip + venv o conda.** Poetry y pip + venv funcionan, pero
requieren más piezas para fijar versiones de Python y bloquear dependencias. uv cubre las tres cosas
con una sola herramienta y es más rápido. conda se descarta porque la mayoría de los proyectos son
puro Python más servicios en contenedores.

**Otra versión de Python (3.11 o 3.13).** 3.12 es estable, tiene soporte amplio en librerías de
datos e IA y es la versión que AGENTS.md ya fija. No hay una razón para subir o bajar.

**Linters separados (black + isort + flake8).** Funcionan, pero son tres herramientas con
configuraciones que pueden chocar. ruff hace formato, orden de imports y lint en una sola pasada y
una sola configuración.

**Otro runner de pruebas (unittest).** Es suficiente para casos simples, pero pytest tiene fixtures,
parametrización y plugins de cobertura que los proyectos van a necesitar. El costo de adoptarlo es
bajo.

**Arranque con scripts o Kubernetes desde el inicio.** Pierde la simplicidad del arranque. k3s queda
reservado al proyecto 09, que es la arquitectura de referencia.

**Licencia Apache-2.0 o GPL-3.0.** Apache-2.0 agrega una cláusula de patentes que aquí no hace falta.
GPL-3.0 limitaría que empresas usen los proyectos en su planta. MIT es corta, permisiva y conocida.

## Consecuencias

- Todo proyecto nuevo debe cumplir el mismo contrato: `Makefile` con `up`, `test` y `lint`, uso de
  uv, ruff, pytest y Docker Compose. Eso facilita el CI pero obliga a que cada `Makefile` esté bien
  hecho, porque el CI solo verifica que los targets corran.
- Un cambio en AGENTS.md o en este ADR afecta a los 10 proyectos. Por eso se cambian con un ADR nuevo.
- El CI corre por proyecto, no por cambio. Crecerá con el monorepo; si el tiempo se vuelve un
  problema, se podrá pasar a un filtro por carpeta modificada. Ese filtro queda fuera de este ADR.
- La licencia MIT se repite en cada proyecto. Si un proyecto necesita otra licencia, debe escribir
  un ADR que lo justifique.
