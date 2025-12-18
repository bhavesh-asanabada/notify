from django.db import models
from calendar_sync.models import CalendarEvent


class ScheduledNotification(models.Model):
    """Tracks scheduled WhatsApp notifications for calendar reminders."""
    event = models.ForeignKey(
        CalendarEvent, on_delete=models.CASCADE, related_name='scheduled_notifications')
    phone_number = models.CharField(max_length=20)  # E.164 format
    reminder_method = models.CharField(max_length=20)  # popup, email, sms
    reminder_minutes = models.IntegerField()  # Minutes before event
    notification_time = models.DateTimeField(db_index=True)
    celery_task_id = models.CharField(max_length=255, blank=True, null=True)
    # scheduled, sent, failed, cancelled
    status = models.CharField(max_length=20, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['notification_time']
        indexes = [
            models.Index(fields=['notification_time', 'status']),
            models.Index(fields=['celery_task_id']),
        ]

    def __str__(self):
        return f"Notification for {self.event.summary} to {self.phone_number} at {self.notification_time}"


class SentNotification(models.Model):
    """Logs successfully sent WhatsApp notifications."""
    scheduled_notification = models.OneToOneField(
        ScheduledNotification,
        on_delete=models.CASCADE,
        related_name='sent_notification'
    )
    twilio_message_sid = models.CharField(max_length=255, unique=True)
    phone_number = models.CharField(max_length=20)
    message_body = models.TextField()
    delivery_status = models.CharField(
        max_length=20, default='sent')  # sent, delivered, read, failed
    error_code = models.CharField(max_length=20, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['twilio_message_sid']),
            models.Index(fields=['-sent_at']),
        ]

    def __str__(self):
        return f"Sent to {self.phone_number} - {self.delivery_status}"


class NotificationError(models.Model):
    """Logs errors in parsing, validation, or sending notifications."""
    ERROR_TYPES = [
        ('parsing', 'Parsing Error'),
        ('validation', 'Validation Error'),
        ('api', 'API Error'),
        ('scheduling', 'Scheduling Error'),
    ]

    event = models.ForeignKey(CalendarEvent, on_delete=models.CASCADE,
                              related_name='notification_errors', null=True, blank=True)
    error_type = models.CharField(max_length=20, choices=ERROR_TYPES)
    error_message = models.TextField()
    field_name = models.CharField(
        max_length=100, blank=True, null=True)  # e.g., 'notify.phone'
    field_value = models.TextField(
        blank=True, null=True)  # The problematic value
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    traceback = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['error_type', 'resolved']),
        ]

    def __str__(self):
        return f"{self.error_type} error at {self.created_at}"
