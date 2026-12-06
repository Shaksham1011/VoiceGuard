FROM python:3.12.8-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml .
COPY src ./src
COPY sample_calls.jsonl .
RUN python -m pip install --no-cache-dir --no-deps .
EXPOSE 8000
CMD ["uvicorn", "voiceguard.api:app", "--host", "0.0.0.0", "--port", "8000"]
