# IT panel only: neither the model nor the training code is needed. Build from the repository root.
FROM python:3.13-slim
RUN pip install --no-cache-dir fastapi==0.168.4 uvicorn==0.54.0 dnspython==2.9.2 segno==1.6.6
COPY src/phishguard/__init__.py /app/phishguard/__init__.py
COPY src/phishguard/panel /app/phishguard/panel
RUN printf '#!/bin/sh\nexec python -m phishguard.panel.cli "$@"\n' > /usr/local/bin/phishguard-panel \
 && chmod +x /usr/local/bin/phishguard-panel \
 && useradd --system --uid 10001 panel \
 && install -d -o panel -m 700 /data
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PHISHGUARD_PANEL_DB=/data/panel.db
USER panel
VOLUME /data
EXPOSE 8100
HEALTHCHECK --interval=30s --timeout=5s CMD ["python", "-c", "import urllib.request as r; r.urlopen('http://127.0.0.1:8100/health', timeout=4)"]
CMD ["phishguard-panel", "serve", "--host", "0.0.0.0"]
