FROM python:3.12-slim
# The control plane manages Git repositories, so it needs the git binary.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --uid 10001 factory \
    && mkdir -p /data/repos \
    && chown factory /data/repos
WORKDIR /srv
COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY alembic ./alembic
RUN pip install --no-cache-dir .
USER factory
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
