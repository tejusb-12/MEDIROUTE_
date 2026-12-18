FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY engine2_daa ./engine2_daa
COPY engine3_dbms ./engine3_dbms
COPY integration_backend ./integration_backend

ENV APP_ENV=production
ENV HOST=0.0.0.0
ENV PORT=8000

EXPOSE 8000

CMD ["sh", "-c", "uvicorn main:app --app-dir integration_backend --host 0.0.0.0 --port ${PORT:-8000}"]
