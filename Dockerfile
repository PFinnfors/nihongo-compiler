FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ api/
COPY programs/ programs/
COPY .env .

CMD ["python", "-m", "api.app"]
