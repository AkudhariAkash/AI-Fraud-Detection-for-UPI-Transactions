FROM python:3.10

WORKDIR /workspace

COPY requirements.txt /workspace/requirements.txt
RUN pip install --no-cache-dir -r /workspace/requirements.txt

COPY . /workspace

CMD ["uvicorn", "gateway_simulator.app:app", "--host", "0.0.0.0", "--port", "8001"]
