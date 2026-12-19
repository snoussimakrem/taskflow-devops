FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TASK_DB=/data/tasks.db
WORKDIR /service
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001:10001 /data
COPY app.py dashboard.html ./
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn","app:app","--host","0.0.0.0","--no-access-log","--no-server-header"]
