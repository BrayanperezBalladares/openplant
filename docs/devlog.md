# Devlog de OpenPlant


- 2026-12-15 · 01-T1 esqueleto (Codex gpt-5.6-luna, 2 rondas): uv + Makefile multiplataforma + Docker/Mosquitto; la ronda 1 falló por lint, cobertura 23 %, CMD sin .venv y healthcheck lento; aprendido: Codex necesita escritura en la caché de uv para verificar con el comando exacto.
- 2026-12-15 · 01-T2 escenarios (Codex gpt-5.6-terra, 3 rondas): pydantic + YAML + overrides + 3 escenarios; fallos: prueba que no mutaba el YAML, errores en cascada de las fallas, escenarios sin averías y mypy oculto tras ruff; aprendido: make lint corta en el primer error, así que verificar todos los pasos antes de dar por buena una ronda.
