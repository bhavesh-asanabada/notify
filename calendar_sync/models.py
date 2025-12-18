from django.db import models
from django.contrib.auth.models import User


class CalendarConnection(models.Model):
    """Stores Google Calendar OAuth credentials for users."""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='calendar_connection')
    access_token = models.TextField()
    refresh_token = models.TextField()
    token_uri = models.CharField(
        max_length=255, default='https://oauth2.googleapis.com/token')
    client_id = models.CharField(max_length=255)
    client_secret = models.CharField(max_length=255)
    scopes = models.JSONField(default=list)
    expiry = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Calendar connection for {self.user.username}"


class CalendarEvent(models.Model):
    """Caches Google Calendar events."""
    event_id = models.CharField(max_length=255, unique=True, db_index=True)
    calendar_connection = models.ForeignKey(
        CalendarConnection, on_delete=models.CASCADE, related_name='events')
    summary = models.CharField(max_length=500)
    description = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=500, blank=True, null=True)
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    timezone = models.CharField(max_length=100, default='UTC')
    is_all_day = models.BooleanField(default=False)
    reminders = models.JSONField(default=dict)  # Stores reminder configuration
    # confirmed, cancelled, tentative
    status = models.CharField(max_length=50, default='confirmed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_synced = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['start_time', 'status']),
            models.Index(fields=['event_id']),
        ]

    def __str__(self):
        return f"{self.summary} at {self.start_time}"
