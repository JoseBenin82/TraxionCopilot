# syntax=docker/dockerfile:1
FROM python:3.13-slim

ENV PORT=8000 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# libgomp1: requerido por scikit-learn y OR-Tools
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY aplicacion ./aplicacion

RUN useradd --system --uid 10001 --no-create-home traxcopilot
USER traxcopilot

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import os,sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/api/v1/health' % os.environ['PORT'], timeout=4).status == 200 else 1)"

# Los hosts de contenedores (Render, Cloud Run, Railway) inyectan PORT. Detras de su proxy TLS
# se confia en X-Forwarded-* para que los redireccionamientos mantengan https.
CMD ["sh", "-c", "exec uvicorn aplicacion.servidor:aplicacion --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
