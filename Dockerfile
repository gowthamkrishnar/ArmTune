# The hosted ArmTune dashboard (app/dashboard.py): results, assembly, proofs, live Z3 checker.
# Linux has no Apple clang, so this image only reads results made on the Mac and runs Z3.
#   docker build -t armtune-dashboard .
#   docker run -p 8080:8080 -e ARMTUNE_DASHBOARD_PASSWORD=... armtune-dashboard
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

RUN pip install "fastapi==0.115.6" "uvicorn==0.32.1" "python-multipart==0.0.20" \
                "z3-solver==5.3.3.0" "pydantic==2.14.2" "PyYAML==6.0.3"

COPY pyproject.toml README.md ./
COPY armtune ./armtune
# The package's other dependencies (LLM SDKs, matplotlib) are for the Mac side only.
RUN pip install --no-deps .

COPY benchmarks ./benchmarks
COPY tests/fixtures ./tests/fixtures
COPY app ./app
COPY results/armtune.db results/proofs.json ./results/
COPY results/report ./results/report

RUN useradd --create-home --uid 10001 armtune && chown -R armtune /app
USER armtune

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz')"
# Fly.io terminates HTTPS in front of the app; trust its X-Forwarded-Proto so the cookie is marked Secure.
CMD ["uvicorn", "app.dashboard:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*"]
