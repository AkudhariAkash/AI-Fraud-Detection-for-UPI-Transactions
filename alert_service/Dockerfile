FROM python:3.10

WORKDIR /workspace

COPY . .

RUN pip install kafka-python requests psycopg2-binary

CMD ["python", "alert_service/app.py"]
