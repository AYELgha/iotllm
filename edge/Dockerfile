FROM python:3.11-slim

WORKDIR /app

COPY edge/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY edge /app

CMD ["python", "publisher.py", "--site", "demo-farm"]

