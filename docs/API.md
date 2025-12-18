# API Documentation

## Overview

This document describes the available API endpoints, management commands, and integration points for the Notify system.

## Web Endpoints

### Calendar Integration

#### Authorize Calendar Connection
```http
GET /calendar/authorize
```

**Description:** Initiates Google OAuth2 flow to connect user's calendar.

**Authentication:** Requires Django login

**Response:** Redirects to Google OAuth consent screen

**Example:**
```bash
curl http://localhost:8000/calendar/authorize
```

---

#### OAuth Callback
```http
GET /calendar/oauth2callback?code=...&state=...
```

**Description:** Handles OAuth2 callback from Google after authorization.

**Authentication:** Requires Django login

**Parameters:**
- `code` (string): Authorization code from Google
- `state` (string): CSRF protection state

**Response:** Success message or error

**Example:**
```
# Automatically called by Google after user authorizes
```

---

#### Calendar Status
```http
GET /calendar/status
```

**Description:** Check calendar connection status for current user.

**Authentication:** Requires Django login

**Response:**
- Connected: Shows last sync time
- Not connected: Link to authorization page

**Example:**
```bash
curl http://localhost:8000/calendar/status
```

---

### Django Admin

#### Base Admin
```http
GET /admin/
```

**Description:** Django admin interface

**Authentication:** Requires admin/staff user

**Features:**
- User management
- Calendar connection management
- Event viewing and editing
- Notification monitoring
- Error tracking

---

## Management Commands

### Test WhatsApp Connection

```bash
python manage.py test_whatsapp <phone_number> [--message "Custom message"]
```

**Description:** Send a test WhatsApp message to verify Twilio configuration.

**Arguments:**
- `phone_number` (required): E.164 format phone number (e.g., +14155552671)
- `--message` (optional): Custom message text (default: "Test message from Notify app")

**Examples:**
```bash
# Basic test
python manage.py test_whatsapp "+14155552671"

# Custom message
python manage.py test_whatsapp "+14155552671" --message "Hello from Notify!"
```

**Output:**
```
Sending test message to +14155552671...
✅ Message sent successfully!
Message SID: SM1234567890abcdef
```

---

### Create Superuser

```bash
python manage.py createsuperuser
```

**Description:** Create Django admin user.

**Interactive prompts:**
- Username
- Email
- Password

---

### Database Migrations

```bash
# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Show migrations
python manage.py showmigrations
```

---

## Celery Tasks

### Periodic Tasks (Auto-executed)

#### Sync All Calendars
```python
from calendar_sync.tasks import sync_all_calendars

# Runs automatically every hour via Celery Beat
# Can be triggered manually:
sync_all_calendars.delay()
```

**Schedule:** Every hour (at minute 0)

**Description:** Syncs all connected calendars, fetching events for the next 7 days.

---

#### Cleanup Old Notifications
```python
from notifications.tasks import cleanup_old_notifications

# Runs automatically daily at 2 AM
# Can be triggered manually:
cleanup_old_notifications.delay()
```

**Schedule:** Daily at 2:00 AM

**Description:** Removes notifications and errors older than 30 days.

---

### Manual Tasks

#### Sync Single Calendar
```python
from calendar_sync.tasks import sync_calendar_events

# Sync specific calendar connection
sync_calendar_events.delay(connection_id=1)
```

**Parameters:**
- `connection_id` (int): CalendarConnection ID

**Returns:** Number of events synced

---

#### Process Single Event
```python
from calendar_sync.tasks import process_calendar_event

# Process specific event
process_calendar_event.delay(
    connection_id=1,
    event_data={...}  # Google Calendar event dict
)
```

**Parameters:**
- `connection_id` (int): CalendarConnection ID
- `event_data` (dict): Google Calendar API event object

---

#### Schedule Event Notifications
```python
from calendar_sync.tasks import schedule_event_notifications

# Schedule notifications for event
schedule_event_notifications.delay(event_id=1)
```

**Parameters:**
- `event_id` (int): CalendarEvent ID

**Returns:** Number of notifications scheduled

---

#### Send WhatsApp Notification
```python
from notifications.tasks import send_whatsapp_notification

# Manually trigger notification
send_whatsapp_notification.delay(scheduled_notification_id=1)
```

**Parameters:**
- `scheduled_notification_id` (int): ScheduledNotification ID

**Note:** Normally executed automatically at reminder time via ETA.

---

#### Update Message Status
```python
from notifications.tasks import update_message_status

# Update delivery status
update_message_status.delay(message_sid='SM1234567890abcdef')
```

**Parameters:**
- `message_sid` (string): Twilio message SID

---

## Python API (Services)

### WhatsAppService

```python
from notifications.services import whatsapp_service

# Send message
result = whatsapp_service.send_message(
    to_number='+14155552671',
    body='Your event starts in 30 minutes!',
    status_callback='https://yourdomain.com/webhook'  # Optional
)

if result['success']:
    print(f"Message SID: {result['message_sid']}")
else:
    print(f"Error: {result['error_message']}")
```

**Methods:**

#### `send_message(to_number, body, status_callback=None)`
Send a WhatsApp message.

**Parameters:**
- `to_number` (str): E.164 phone number
- `body` (str): Message text
- `status_callback` (str, optional): Webhook URL for status updates

**Returns:**
```python
{
    'success': bool,
    'message_sid': str or None,
    'error_code': str or None,
    'error_message': str or None
}
```

---

#### `format_event_reminder_message(event_summary, event_start, event_location=None, minutes_until=None)`
Format a reminder message for a calendar event.

**Parameters:**
- `event_summary` (str): Event title
- `event_start` (str): Formatted start time
- `event_location` (str, optional): Event location
- `minutes_until` (int, optional): Minutes until event

**Returns:** Formatted message string

**Example:**
```python
message = whatsapp_service.format_event_reminder_message(
    event_summary='Team Meeting',
    event_start='December 18, 2025 at 10:00 AM',
    event_location='Conference Room A',
    minutes_until=30
)
# Returns formatted message with emoji
```

---

#### `get_message_status(message_sid)`
Get current status of a sent message.

**Parameters:**
- `message_sid` (str): Twilio message SID

**Returns:**
```python
{
    'success': bool,
    'status': str,  # sent, delivered, read, failed
    'error_code': str or None,
    'error_message': str or None,
    'date_sent': datetime,
    'date_updated': datetime
}
```

---

### GoogleCalendarService

```python
from calendar_sync.services import get_calendar_service
from calendar_sync.models import CalendarConnection

# Get connection
connection = CalendarConnection.objects.get(user=user)

# Create service
service = get_calendar_service(connection)

# Fetch events
events = service.fetch_upcoming_events(days_ahead=7)

# Get reminders
reminders = service.get_event_reminders(event_data)
```

**Methods:**

#### `fetch_upcoming_events(days_ahead=7, calendar_id='primary')`
Fetch upcoming calendar events.

**Parameters:**
- `days_ahead` (int): Number of days to look ahead
- `calendar_id` (str): Calendar ID (default: 'primary')

**Returns:** List of event dictionaries

---

#### `get_event_reminders(event, calendar_id='primary')`
Get reminders for an event.

**Parameters:**
- `event` (dict): Google Calendar event
- `calendar_id` (str): Calendar ID

**Returns:** List of reminder dictionaries
```python
[
    {'method': 'popup', 'minutes': 30},
    {'method': 'email', 'minutes': 1440}
]
```

---

### EventDescriptionParser

```python
from notifications.parsers import parser

# Parse event description
result = parser.parse(description)

# Get phone numbers only
phones = parser.extract_phone_numbers_only(description)
```

**Methods:**

#### `parse(description)`
Parse all notify.* fields from description.

**Parameters:**
- `description` (str): Event description text

**Returns:**
```python
{
    'phones': ['+14155552671', '+19175551234'],
    'errors': [
        {
            'type': 'validation',
            'field': 'notify.phone',
            'value': '123',
            'message': 'Number too short'
        }
    ]
}
```

---

#### `extract_phone_numbers_only(description)`
Convenience method to extract only valid phone numbers.

**Parameters:**
- `description` (str): Event description text

**Returns:** List of E.164 phone numbers

**Example:**
```python
description = '''
Meeting notes
notify.phone[+14155552671, +19175551234]
'''

phones = parser.extract_phone_numbers_only(description)
# Returns: ['+14155552671', '+19175551234']
```

---

## Model API

### CalendarConnection

```python
from calendar_sync.models import CalendarConnection

# Get user's connection
connection = CalendarConnection.objects.get(user=user)

# Check if token expired
if connection.expiry and connection.expiry < timezone.now():
    # Refresh token needed
    service.refresh_access_token(connection)
```

**Fields:**
- `user`: One-to-one with Django User
- `access_token`: OAuth access token
- `refresh_token`: OAuth refresh token
- `expiry`: Token expiration datetime
- `scopes`: List of granted scopes

---

### CalendarEvent

```python
from calendar_sync.models import CalendarEvent

# Get upcoming events
events = CalendarEvent.objects.filter(
    start_time__gte=timezone.now(),
    status='confirmed'
).order_by('start_time')

# Get events with notifications scheduled
events_with_notifs = CalendarEvent.objects.filter(
    scheduled_notifications__isnull=False
).distinct()
```

**Fields:**
- `event_id`: Google Calendar event ID (unique)
- `summary`: Event title
- `description`: Event description (contains notify.phone[])
- `start_time`, `end_time`: Event timing
- `reminders`: JSON field with reminder config
- `status`: confirmed, cancelled, tentative

---

### ScheduledNotification

```python
from notifications.models import ScheduledNotification

# Get pending notifications
pending = ScheduledNotification.objects.filter(
    status='scheduled',
    notification_time__gte=timezone.now()
)

# Cancel notification
notification = ScheduledNotification.objects.get(id=1)
notification.status = 'cancelled'
notification.save()

# Revoke Celery task
from notify.celery import app
app.control.revoke(notification.celery_task_id)
```

**Fields:**
- `event`: Foreign key to CalendarEvent
- `phone_number`: E.164 phone number
- `notification_time`: When to send
- `celery_task_id`: For task revocation
- `status`: scheduled, sent, failed, cancelled

---

### SentNotification

```python
from notifications.models import SentNotification

# Get delivery statistics
stats = SentNotification.objects.values('delivery_status').annotate(
    count=Count('id')
)

# Get messages by status
delivered = SentNotification.objects.filter(
    delivery_status='delivered'
)
```

**Fields:**
- `twilio_message_sid`: Twilio message ID
- `phone_number`: Recipient
- `message_body`: Sent text
- `delivery_status`: sent, delivered, read, failed
- `sent_at`, `delivered_at`, `read_at`: Timestamps

---

### NotificationError

```python
from notifications.models import NotificationError

# Get unresolved errors
errors = NotificationError.objects.filter(
    resolved=False
).order_by('-created_at')

# Mark errors as resolved
NotificationError.objects.filter(
    error_type='parsing',
    created_at__lt=timezone.now() - timedelta(days=7)
).update(resolved=True)
```

**Fields:**
- `error_type`: parsing, validation, api, scheduling
- `error_message`: Description
- `field_name`, `field_value`: Problematic field
- `resolved`: Boolean flag

---

## Webhooks (Optional)

### Twilio Status Callback

If you configure `status_callback` when sending messages, Twilio will POST to your endpoint:

```python
# views.py
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from notifications.tasks import update_message_status

@csrf_exempt
def twilio_status_webhook(request):
    if request.method == 'POST':
        message_sid = request.POST.get('MessageSid')
        status = request.POST.get('MessageStatus')
        
        # Update asynchronously
        update_message_status.delay(message_sid)
        
        return HttpResponse(status=200)
    return HttpResponse(status=405)
```

**Twilio POST Parameters:**
- `MessageSid`: Message identifier
- `MessageStatus`: queued, sending, sent, delivered, read, failed
- `ErrorCode`: If failed
- `ErrorMessage`: If failed

---

## Error Codes

### Twilio Error Codes
- `63015`: User not in sandbox or not opted-in
- `63016`: Message outside 24-hour window
- `63018`: Rate limit exceeded
- `63020`: Business Manager account issue
- `63003`: Invalid WhatsApp number

### Custom Error Types
- `parsing`: Failed to parse notify.phone[] field
- `validation`: Invalid phone number format
- `api`: External API error (Google/Twilio)
- `scheduling`: Celery task scheduling error

---

## Rate Limits

### Google Calendar API
- **Queries per day:** 1,000,000
- **Queries per 100 seconds per user:** 20,000

### Twilio WhatsApp
- **Sandbox:** 1 message per 3 seconds
- **Production:** 80-400 messages per second

### Celery
- **No hard limit:** Limited by worker count and Redis capacity

---

## Authentication

### Django Admin
- Session-based authentication
- CSRF protection enabled
- Login required decorator on views

### Google Calendar
- OAuth2 authorization code flow
- Refresh tokens stored in database
- Automatic token refresh on expiry

### Twilio
- Account SID + Auth Token in environment variables
- No user authentication required
- Rate limiting via Twilio

---

## Best Practices

### Error Handling
```python
try:
    result = whatsapp_service.send_message(phone, message)
    if not result['success']:
        # Log error
        logger.error(f"Failed to send: {result['error_message']}")
except Exception as e:
    # Handle unexpected errors
    logger.exception("Unexpected error")
```

### Phone Validation
```python
from notifications.parsers import parser

# Always validate before sending
result = parser.parse(description)
if result['errors']:
    # Log validation errors
    for error in result['errors']:
        NotificationError.objects.create(...)
```

### Task Scheduling
```python
# Use ETA for future execution
send_whatsapp_notification.apply_async(
    args=[notification_id],
    eta=notification_time  # datetime object
)

# Store task ID for revocation
notification.celery_task_id = result.id
notification.save()
```

### Token Refresh
```python
# Check expiry before API calls
if connection.expiry < timezone.now():
    connection = service.refresh_access_token(connection)
```
