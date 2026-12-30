FROM python:3.15-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/
LABEL Maintainer="NIPKaart <hello@nipkaart.nl>"

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache
COPY . /app
RUN uv sync --locked --no-dev --no-editable --no-cache
ENV XDG_STATE_HOME=/data PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

ENTRYPOINT ["/app/.venv/bin/offstreet"]
CMD ["--help"]
