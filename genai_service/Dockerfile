FROM python:3.10

WORKDIR /app

COPY . .

RUN pip install fastapi uvicorn google_genai python-dotenv

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
