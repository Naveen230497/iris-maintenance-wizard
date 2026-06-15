FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY . /app

ENV PYTHONPATH=/app
ENV PORT=8000

# Optionally run the initial DB seed here, but it's recommended to do it in a startup script if persistent volume is used
RUN python backend/data/generate_synthetic.py || true
RUN python backend/data/seed_knowledge_graph.py || true

EXPOSE 8000

CMD uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}
