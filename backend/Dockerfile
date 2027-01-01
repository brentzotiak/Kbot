FROM python:3.11-slim

WORKDIR /app
COPY KBOT/backend/requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["gunicorn", "wsgi:app"]
