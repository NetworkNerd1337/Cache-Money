# ShelfLife services. One image, one command — the API.
# The database is a SQLite file the API creates on first
# start, seeded from data/seed.json.
FROM python:3.13-slim
WORKDIR /app
COPY services/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY shelflife/ ./shelflife/
COPY data/ ./data/
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "uvicorn", "shelflife.api:app", "--host", "0.0.0.0", "--port", "8000"]
