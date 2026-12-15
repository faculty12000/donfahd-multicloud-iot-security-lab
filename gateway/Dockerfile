FROM python:3.13.18-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir "pip==26.3.1" \
    && python -m pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 lab \
    && mkdir /data && chown lab:lab /data
COPY gateway gateway
COPY simulator simulator
COPY security security
COPY cloud cloud
ENTRYPOINT ["python", "/app/gateway/container_entrypoint.py"]
CMD ["python", "-m", "gateway.app.main"]
