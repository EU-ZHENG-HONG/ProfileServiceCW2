FROM python:3.13-slim-bookworm AS wheels
WORKDIR /build
RUN apt-get update \
    && apt-get install -y --no-install-recommends g++ unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-docker.txt .
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels -r requirements-docker.txt

FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl libgssapi-krb5-2 \
    && curl -fsSLo /tmp/microsoft-prod.deb https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb \
    && dpkg -i /tmp/microsoft-prod.deb \
    && rm /tmp/microsoft-prod.deb \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=wheels /wheels /wheels
COPY requirements-docker.txt .
RUN python -m pip install --no-cache-dir --no-index --find-links=/wheels -r requirements-docker.txt \
    && rm -rf /wheels \
    && useradd --uid 10001 --create-home appuser
COPY app.py api.py auth.py db.py profiles.py preferences.py admin_profiles.py openapi.yaml ./
USER appuser
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=8)"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "5000"]
