FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY scenarios ./scenarios
RUN uv sync --frozen --no-dev

RUN useradd --create-home appuser
USER appuser

CMD ["python", "-m", "openplant_sim"]
