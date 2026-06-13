# services/notifications/Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Copy the email_campaign scripts from the monolith root
COPY ../../email_campaign ./email_campaign

# Run migrations then start the queue consumer
CMD ["sh", "-c", "python manage.py migrate && python -m notifications_service.queue_consumer"]

