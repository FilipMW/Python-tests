# Replaces the upstream Dockerfile (Debian buster + Poetry 1.1 no longer build).
FROM python:3.9-slim-bookworm
ENV PYTHONUNBUFFERED=1 POETRY_VIRTUALENVS_IN_PROJECT=true
WORKDIR /app
RUN pip install --no-cache-dir "poetry==1.8.5"
COPY backend/poetry.lock backend/pyproject.toml ./
# The old aiosql version imports pkg_resources, which needs setuptools in the venv.
RUN poetry install --only main --no-root --no-interaction \
 && .venv/bin/pip install --no-cache-dir "setuptools<70"
COPY backend/ ./
EXPOSE 8000
# Several worker processes: upstream's async login runs bcrypt synchronously, which blocks a
# process's event loop for ~140 ms per login. With one process, every request queues behind logins.
# More processes don't fix that bug, they contain it (load test: p95 2.1 s with 1 process).
ENV WEB_CONCURRENCY=4
CMD ["sh", "-c", "poetry run alembic upgrade head && poetry run uvicorn --host 0.0.0.0 --port 8000 --workers $WEB_CONCURRENCY app.main:app"]
