# services/notifications/notifications_service/models.py
from django.db import models

class Notification(models.Model):
    TYPES = [
        ('like', 'Like'), ('comment', 'Comment'), ('follow', 'Follow'),
        ('message', 'Message'), ('order', 'Order'), ('system', 'System'),
    ]
    user_id        = models.IntegerField()  # No ForeignKey — just the ID
    sender_id      = models.IntegerField(null=True, blank=True)
    notification_type = models.CharField(max_length=50, choices=TYPES)
    message        = models.TextField()
    is_read        = models.BooleanField(default=False)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class DeviceToken(models.Model):
    user_id   = models.IntegerField()  # No ForeignKey
    token     = models.CharField(max_length=500)
    platform  = models.CharField(max_length=20)  # 'ios' or 'android'
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

