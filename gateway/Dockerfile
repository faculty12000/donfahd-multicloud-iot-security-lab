FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir "pip>=26.2,<27" \
    && python -m pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 lab \
    && mkdir /data && chown lab:lab /data
COPY gateway gateway
COPY simulator simulator
COPY security security
COPY cloud cloud
ENTRYPOINT ["python", "/app/gateway/container_entrypoint.py"]
CMD ["python", "-m", "gateway.app.main"]
