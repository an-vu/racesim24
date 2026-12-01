FROM python:3.12-alpine

# Unbuffered logs, and every browser gets a race of its own: the image is for hosting RS24
# where strangers open it, not for one household sharing a race
ENV PYTHONUNBUFFERED=1 \
    RS24_PRIVATE_RACES=1

WORKDIR /app

# Install dependencies first so this layer is reused when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5001

# gunicorn, listening on every interface so the published port is reachable. One worker: the
# races are kept in its memory, so a second worker wouldn't know the first one's races.
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "1", "--threads", "8", "routes:app"]
