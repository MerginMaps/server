FROM python:3.12.15-slim-trixie AS builder
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN pip install pipenv==2026.11.0
WORKDIR /build
COPY Pipfile Pipfile.lock ./
RUN pipenv requirements --hash --categories "packages telemetry" > requirements.txt
# dependencies are installed into a virtualenv copied to the final image,
# so pipenv and build leftovers are not part of it
RUN python -m venv --without-pip /venv && \
    pip --python /venv/bin/python install --require-hashes --no-deps -r requirements.txt

FROM python:3.12.15-slim-trixie
ARG BUILD_HASH="unknown"
ARG VERSION
ENV BUILD_HASH=${BUILD_HASH} \
    VERSION=${VERSION} \
    TZ=Europe/London \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/venv/bin:$PATH \
    PORT=5000

# libmagic is loaded by python-magic at runtime
RUN apt-get update && \
    apt-get install -y --no-install-recommends libmagic1 && \
    rm -rf /var/lib/apt/lists/*

# same user and groups as the server image, the console shares its data dir
RUN groupadd -r mergin -g 901 && \
    groupadd -r mergin-family -g 999 && \
    useradd -u 901 -r --home-dir /app --create-home -g mergin -G mergin-family -s /sbin/nologin mergin

COPY --from=builder /venv /venv
WORKDIR /app
COPY mergin ./mergin
COPY config.py gunicorn-logging.conf console.py ./

USER mergin
EXPOSE 5000
# files created by console get the same permissions as by server; exec keeps gunicorn as PID 1 to receive signals
ENTRYPOINT ["/bin/sh", "-c", "umask 0027 && exec \"$@\"", "--"]
CMD ["gunicorn", "--config", "config.py", "console:application"]
