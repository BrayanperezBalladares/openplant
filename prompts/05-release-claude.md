# 05 — Cierre y publicación (Claude Code)

Cuando todas las tareas del spec estén fusionadas.

```text
El proyecto NN está implementado. Ciérralo para publicarlo:

1. Verificación independiente: lanza el verificador de gentle-ai (opus) para comprobar cada criterio de aceptación del spec ejecutándolo de verdad desde un clon limpio con docker compose up. Tráeme una tabla criterio → cumple/no cumple → evidencia.
2. Mide la métrica de éxito del spec con un script en projects/NN/scripts/measure.py y guarda el resultado.
3. Subagente doc-writer: README completo según AGENTS.md, con la métrica medida y un diagrama Mermaid.
4. Revisa la Definición de terminado de AGENTS.md punto por punto y dime qué falta.
5. Si todo cumple, prepara el release: tag vNN.0.1 y notas de versión con gh release create --draft. No lo publiques.
6. Ejecuta /build-in-public proyecto NN para el devlog y el post.

Muéstrame la tabla de verificación, la métrica y el borrador del post.
```
