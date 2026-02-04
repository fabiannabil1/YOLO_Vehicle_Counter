FROM python:3.11-slim

WORKDIR /app
COPY requirements/ ./requirements/
RUN pip install --no-cache-dir -r requirements/api.txt

COPY app/ ./app/
ENV PYTHONPATH=/app

CMD ["uvicorn", "app.ws_main:app", "--host", "0.0.0.0", "--port", "8001"]
