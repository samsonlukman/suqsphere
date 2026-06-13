import json, boto3, django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notifications_service.settings')
django.setup()

from notifications_service.models import Notification, DeviceToken
sqs = boto3.client('sqs', region_name=os.environ['AWS_REGION'])
QUEUE_URL = os.environ['NOTIFICATIONS_QUEUE_URL']

def send_push(user_id, message):
    tokens = DeviceToken.objects.filter(user_id=user_id, is_active=True)
    for t in tokens:
        # Use firebase-admin or APNs to send push notification
        pass  # implement your push logic here

def send_email(user_id, subject, body):
    # Reuse logic from email_campaign/send_batch.py
    # Import the function directly:
    import sys
    sys.path.insert(0, '/app/email_campaign')
    # Or inline the SES call here using boto3
    ses = boto3.client('ses', region_name=os.environ['AWS_REGION'])
    # ses.send_email(...) — implement per your existing send_batch.py logic
    pass

def handle_event(event):
    n = Notification.objects.create(
        user_id=event['user_id'],
        sender_id=event.get('sender_id'),
        notification_type=event['type'],
        message=event['message'],
    )
    if event.get('push'):
        send_push(event['user_id'], event['message'])
    if event.get('email'):
        send_email(event['user_id'], event['subject'], event['message'])

def poll():
    while True:
        resp = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=20,
        )
        for msg in resp.get('Messages', []):
            handle_event(json.loads(msg['Body']))
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg['ReceiptHandle'])

if __name__ == '__main__':
    poll()

