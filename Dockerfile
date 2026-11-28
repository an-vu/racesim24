FROM python:3.12-alpine

# Unbuffered logs, and listen on every interface so the published port is reachable
ENV PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=5001

WORKDIR /app

# Install dependencies first so this layer is reused when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5001

CMD ["python", "routes.py"]
