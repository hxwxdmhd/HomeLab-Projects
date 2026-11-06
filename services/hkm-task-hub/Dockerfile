FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY hkm_task_hub ./hkm_task_hub
RUN pip install --no-cache-dir . && useradd -r -u 10001 -m hkm
USER hkm
EXPOSE 8643
CMD ["uvicorn", "hkm_task_hub.main:app", "--host", "0.0.0.0", "--port", "8643", "--no-access-log"]
